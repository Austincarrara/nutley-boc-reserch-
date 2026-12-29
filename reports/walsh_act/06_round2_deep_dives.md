# 6. Round 2: deep dives on the round-1 leads

**How to read this file.** Same rules as `03`: every item is a *concern to check*, not a finding that anyone broke the law. Each section separates **Verified** (read directly from a cited record) from **Inference** (our reading of what the records might mean). "Confidence" is about whether the facts are right and worth a records request, not about wrongdoing.

Sources: `file.pdf p.N` is a document in `data/` (text in `data/boc.sqlite3`, table `pages`). CSVs named here are in this folder and are rebuilt by `python report_walsh_act_checks.py --round2` (database only) and `python report_walsh_act_elec_live.py` (live ELEC pull, the only networked script). ELEC live data was pulled on Dec 29, 2026.

## Summary of what changed since round 1

| Round-1 lead | Round-2 result | Direction |
|---|---|---|
| C1 Antonelli Kantor Rivera / Dassa-Haines / O'Toole Scrivo gifts | ELEC's live data shows **no refund or adjustment** for any of these gifts in any commissioner committee, although the same filer system records adjustments elsewhere (a −$500 "ADJUSTMENTS" entry in Petracco's 2020 committee). No other commissioner-donor reached a non-fair-and-open award in the extended check. | **Stronger** (C1a, C1b); C1c unchanged |
| C3 "Four late reserve transfers" | Re-read in full: all of them move unspent **prior-year operating reserves into the Capital Improvement Fund**. It is a yearly pattern (2019–2026), not four outliers. Round 1 misread RES 277-19's $1,375,000 as a "from" line: it is the *to* line (Capital Improvement Fund) and the resolution's total. Round 1 said no audit mentions them: the audits **do record** them in the appropriation-reserve schedules, without comment. | **Stronger and reframed** |
| C2 777 Bloomfield, "missing $770,000" | The 2025 audit's analysis of capital cash (C-3, p.113) shows the full $9.8M disbursed for Ord. 3574 in 2025 (verified 2026-12-29), while posted bill lists show $9,030,000. 92% of the price was paid to the sellers before the Dec 1, 2025 deed. Financing traced: $1.8M down payment from the Capital Improvement Fund plus an $8M note at 4.25%. | **Partly resolved / reframed** |
| C5 Montillo Electric | The company's own website gives the same address Nutley uses (319 Ridge Rd, Lyndhurst) and says its owner John Montillo was a Lyndhurst commissioner. The identity link is now **confirmed**. No Montillo gifts to Nutley commissioners. | Identity **stronger**; Nutley impropriety **weaker** |
| C4 Viridian | Vendor identified (Viridian Environmental, 7 Oak Pl Ste 3 / P.O. Box 3009, Montclair; president Flint Kinkade per its website). **No ELEC gifts** from it or anyone listing it as employer. Change orders pushed 5 Viridian contracts from under $17,500 to over it (corrected 2026-12-29: round 2 said 15 of 23 change orders did). | Donor link **weaker**; procurement-splitting question stands |
| C6 PILOTs | Redevelopers and agreements listed; **no ELEC gifts** from redevelopers or Prism's people to any commissioner (for a Gerard Tucci's 2012–2016 gifts, see §5). New: the 2025 Prism settlement (RES 141-25) and RES 144-25, a $177,996.71 refund to PB Nutclif Master of escrow charges (corrected 2026-12-29). | Donor angle **weaker**; settlement terms are a new open question |

---

## 1. Pay-to-play, checked against ELEC directly

### 1a. Refund check (live ELEC)

**Verified.**
- We pulled every itemized expenditure of all 21 candidate committees the commissioners have used since 2012 (ELEC entity ids in `report_walsh_act_elec_live.py`): **1,087 expenditures** (`elec_live_committee_expenditures.csv`). None is a refund to Antonelli Kantor Rivera, Dassa-Haines, Joseph Haines, Kevin O'Toole, Thomas Scrivo or O'Toole Scrivo. The only rows that match "refund/return" or those names are two bank fees and two checks from Tucci's committees to "Election Fund of Kevin O'Toole" (2016, $1,000, later voided as "never cleared bank") (`elec_live_refund_check.csv`).
- We also pulled every contribution the committees reported. The only negative or adjusted entry in all of them is "318 REALTY LLC, −$500.00, ADJUSTMENTS, 2018-06-28" in Petracco's 2020 committee (ELEC entity 379602). This shows the committees' filings can carry an adjustment, and none was filed for the gifts in `03` C1.
- Statewide, ELEC lists Antonelli Kantor Rivera giving the Essex County Democratic Committee $1,500 (Aug 2, 2023), then $2,500 each on Nov 24, 2023, Mar 13, 2024, Feb 26, 2025 and May 30, 2025; Ramon E. Rivera $2,500 (Mar 20, 2026); and "Kantor Rivera, Antonelli" $5,000 (Jun 4, 2026), all at 354 Eisenhower Pkwy, Livingston (`elec_firm_contributions_statewide.csv`). Party-committee gifts do not themselves bar a municipal award (see `03` C1), but they show the firm's pattern of giving around its public clients.
- Dassa-Haines Architectural Group LLC has exactly one contribution in ELEC's whole database: $250 to Tucci on Mar 21, 2024. Joseph Haines's only one is the same-day $250 to Tucci. Both list 75 East Passaic Avenue, Nutley.

**Inference.** The innocent explanation offered in round 1 (a refund within 60 days, N.J.S.A. 19:44A-20.9) is **not visible in ELEC's public data**. A refund could still exist off the record (for example, a check returned but not reported), so the R-1 reports themselves and the firms' Business Entity Disclosure Certifications remain the deciding records (`05` items 1–2).

**Confidence: High** that the refunds are not in ELEC's public data as of Dec 29, 2026.

**Not reached.** ELEC's Business Entity Annual Disclosure (Form BE) and Chapter 271 filings are not in the contribution and expense search we could query, and we did not find a public search page for them. The firms' ownership (the >10% attribution rule for the O'Toole Scrivo partners) therefore remains open.

### 1b. Every commissioner, every year, every vendor

`pay_to_play_all_vendors.csv` pairs every gift over $200 (2009–2025) to any of the five commissioners' committees with any Township payee whose name, or whose employee's stated employer, matches the giver (the repo's `campaign_vendor_matches` table, so exact or near-exact names only; public bodies dropped). It finds **153 gift–vendor pairs, 60 vendors, all five commissioners**.

**Verified results.**
- Only **7 rows** (6 distinct gift–award pairs; the Antonelli Kantor Rivera row is listed twice) have a non-fair-and-open or professional-services award naming the vendor within 365 days after the gift: the three already in `03` (Antonelli Kantor Rivera RES 305-23; O'Toole and Scrivo → RES 361-24; Haines → RES 323-24) and two 2011/2013 gifts by Robert Searle (C. Walter Searle insurance agency) to Tucci before RES 70-12 and RES 31-14. RES 70-12's agenda text says "(Fair & Open)", which would exempt it. (Added 2026-12-29: the same file shows other Searle gifts of $500 followed by Searle awards whose agenda text does not say "fair and open": RES 67-15, $34,500, 18 days after a Feb 13, 2015 gift, and RES 308-16, $34,500, 306 days after a Feb 4, 2016 gift. The gifts are from individuals, so they count only for an owner of more than 10% (19:44A-20.6). From RES 253-18 (2018) through RES 276-24 (2024) the Searle awards are described as fair-and-open.)
- The script missed RES 294-24 (the 2025 Antonelli renewal) because that agenda text spells the firm differently; round 1 caught it by hand. Name-key matching undercounts. It does not overcount.
- **Nutley Park ShopRite** gave in its own name to four commissioners and, through an employee, to the fifth: Tucci $300 (2016), $300 (2019), $2,500 (Feb 24, 2023) and $2,500 (Mar 21, 2024); Kelly $500 twice (2023); Evans $500 (2010) and $1,000 (Feb 20, 2024); Petracco $1,100 (2010), $550 (2013), $650 (2016), $1,000 (Oct 19, 2023), $1,000 (Apr 4, 2024) and $1,500 (Sep 18, 2025); and Carol Locurcio, employer Nutley Park ShopRite, $1,000 to Scarpelli (Apr 21, 2024). Township bill lists show $4,371–$27,156 a year to "Nutley Park Shop-Rite" (2018–2026), above $17,500 in 2023–2026. (Corrected 2026-12-29: round 2 said the business gave to all five, omitted several gifts, and gave the yearly range as $14,501–$27,156.) No contract award naming it was found.

**Inference.** Outside the three firms already flagged, the data does not show a donor-to-no-bid pattern. The ShopRite purchases are likely small retail buys, but the yearly total sometimes passes $17,500. Whether they ran under a contract with an anticipated value above $17,500 (which would bring them under 19:44A-20.5) is a question, not a finding. **Confidence: Medium** (facts); **Low** (significance).

---

## 2. 777 Bloomfield Avenue

The ownership, deed and vote history is in `reports/who_sells_to_whom.md` §2.1 and is not repeated here. New in this round:

### 2a. How it was paid for

**Verified.**
- ORD 3574 sets the cost at $9,800,000: "$8,000,000" in bonds or notes plus "the said $1,800,000 down payment" (`2024-12-03_ordinance_BOC_Ord_3574_Intro_6f1803.pdf` p.2; adopted `2025-01-07_ordinance_BOC_Ord_3574_-_Adopt_9a7f17.pdf` p.2).
- The 2025 Annual Financial Statement lists the down payment table for Ord. 3574 as "9,800,000.00 / 8,000,000.00 / 1,800,000.00" (`undated_financial_2025_Annual_Financial_Statement_4d6b0f.pdf` p.66). It shows the Capital Improvement Fund receiving "$1,800,000.00" from the 2025 budget and "$2,000,000.00" from "2024 Appropriation Reserves" (p.65).
- An $8,000,000 bond anticipation note was issued **Mar 14, 2025** at **4.25%**, maturing Mar 13, 2026, with **$340,000** interest due (`undated_financial_2025_Annual_Financial_Statement_4d6b0f.pdf` p.56; `undated_financial_2025_Annual_Debt_Statement_4cc23e.pdf` p.11).
- The 2026 budget presentation calls the "$7.75M 777 Building balance" a "short-term renewable Note" structured "to transition to the School District in 2032" (`undated_financial_2026_Adopted_Municipal_Budget_Presentation_with_Certified_Tax_Rate_b0b9f4.pdf` p.12). The 2026 budget carries "BOE Lease Payment – 777 Building" at $220,000 (`undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf` p.27).
- On May 6, 2025 the finance presentation said "we released a capital improvement reserve for our initial payment for the new school at 777 Bloomfield Avenue" (`2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf` p.41).

**Inference.**
- On Jan 21, 2025 Commissioner Evans said the first interest payment "would be covered by the lease agreement" (quoted in `who_sells_to_whom.md`). The first year's note interest ($340,000) is larger than the school lease ($220,000). The gap may be covered by the On3 PILOT money the Township also cited, but the records we have don't show that. **Confidence: Medium.**
- The 777 down payment came out of the Capital Improvement Fund, and that fund is refilled each year by the reserve sweeps in §3. The $2,000,000 sweep of June 17, 2025 came three months after the fund paid the down payment. See §3.

### 2b. The payments and the "missing $770,000"

**Verified** (`bloomfield_777_payments.csv`).
- Eleven 2025 bill lists (Jan 21 – Sep 2, 2025) pay 777 Nutley, LLC a total of **$9,030,000.00**. All of these came before the deed, dated **Dec 1, 2025** (Essex County Register instrument 2026000770, per `who_sells_to_whom.md`).
- On Sep 16, 2025, after $9,030,000 had been paid, Evans said: "The Township purchased -- as yet, actually, we -- we're about to. We're waiting for the clearance." (`2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf` p.46).
- Every 2025 bill list from Aug 5, 2025 to Jan 20, 2026 reconciles (parsed total = stated total), and none has another 777 line. The bill lists are therefore not missing a page.
- (Verified 2026-12-29.) The 2025 audit's analysis of General Capital Fund cash (C-3) lists Ord. 3574 with $8,000,000 of note proceeds received, $9,800,000 disbursed and $1,800,000 transferred from the Capital Improvement Fund, leaving no balance (`undated_financial_2025_Audit_14b4b2.pdf` p.113); the schedule of deferred charges (C-4, p.114) shows the $8,000,000 fully expended. The schedule of improvement authorizations (C-5) shows "3574 Acquisition of Lands and the Buildings and Structures Thereon 01/07/25 9,800,000.00 … $8,000,000.00 $1,800,000.00 9,800,000.00" (`undated_financial_2025_Audit_14b4b2.pdf` p.116; the page text is stored mirror-reversed, so we re-reversed it to read it; p.122 separately lists the $8,000,000 note under Ord. 3574). Together these show the full $9.8M was disbursed in 2025, leaving no balance.
- Two later bill-list lines go to the seller: $1,750.00 (Feb 3, 2026, PO 26-00157), which matches RES 379-25's refund of land-use fees (Tucci abstained), and **$15,000.00 (Dec 1, 2026, PO 26-04166)**, which has no stated purpose (`2026-12-01_bill_list_BOC_Bill_List_-_12-1-26_58ec8c.pdf` p.2).
- Minutes for Mar 18, 2025 (which approved $955,634) and Sep 2, 2025 (which approved $762,366) are not on the Township's document host. The repo's scraper found the agenda, resolutions and bill list for both meetings but no minutes (`remote_documents` table, last fetched Dec 11, 2026).

**Inference.** The $770,000 was disbursed in 2025 (C-3) through a route that did not appear on a posted bill list, most likely at or around the Dec 1, 2025 closing (a wire at closing or a title or escrow company). That it was paid is now verified; the route is not, and the closing statement would settle it. A separate question is what security the Township held while it had paid 92% of the price to a private LLC (whose investment group, by the commissioner's own statement, includes his brother; corrected 2026-12-29: which owner is the brother is not shown) before taking title. The records would be an escrow agreement, a mortgage or lien, title insurance, or a performance bond. **Confidence: Medium.**

*Added 2026-12-29 (second review):* the Dec 2, 2025 bill list, the day after the deed, pays Guardian Title Services, LLC $24,442.00 (P.O. 25-04024), charged to the Revenue and Finance column like every 777 payment. Commissioner Tucci voted "Aye, with the exception of Item Number 25-04024" (`2025-12-02_minutes_BOC_Minutes_-_12-2-25_4d9c5b.pdf` p.5; `2025-12-02_bill_list_BOC_Bill_List_-_12-2-25_77d4b9.pdf` p.2). No other Guardian Title payment is on any bill list (2016–2026). The timing and his abstention suggest a title company handled the 777 closing. That is an inference until the invoice or closing statement is seen. Because the payment is on a bill list, it is not part of the $770,000.

### 2c. Local Finance Board approval

**Verified.** Under N.J.S.A. 40A:12-5(b) an installment purchase needs Local Finance Board approval only if its principal schedule departs from the Local Bond Law or the debt goes past the statutory limit. A supplemental debt statement must be filed either way (`data/boc.sqlite3` table `law_sections`, 40A:12-5). The 2026 presentation says Nutley uses 11.1% of its borrowing limit (`…Presentation_with_Certified_Tax_Rate_b0b9f4.pdf` p.13–14). Nutley also financed the purchase with a Local Bond Law note under ORD 3574.

**Inference.** LFB approval was probably **not required**. We found no LFB filing and no supplemental debt statement for the installment agreement in the repo's records. Ask for the supplemental debt statement (`05` C-items). **Confidence: Medium.**

### 2d. Related-party votes

**Verified** (`tucci_related_party_votes.csv`, 24 votes). Commissioner Tucci abstained on ORD 3574, ORD 3575, RES 1-25 and RES 379-25 (777), on ORD 3562 (Diamond Spring tax exemption, Sep 3, 2024) and on RES 144-24 (Diamond Spring Café liquor licence, Jun 6, 2024). He was absent for RES 383-24. He voted **aye on ORD 3576** (moving the Diamond Spring financial agreement to Soho Park Realty) on **Jan 7, 2025**, the same night he abstained on the 777 ordinances, and aye on RES 154-23 (Diamond Spring redevelopment agreement, Jul 6, 2023). Robert Grogan and John Canella co-own 777 Nutley with Gerard Tucci and also owned Diamond Spring (`who_sells_to_whom.md` §4.1). ELEC lists Robert Grogan at "P O Box 295, Florham Park", the same box given for 777 Nutley, LLC in `business_entities` (`elec_people_contributions_statewide.csv`).

**Correction to round 1.** `03` C2 said the Local Government Ethics Law "bars an official from acting where a relative has an interest". The statute's "member of immediate family" means only "the spouse or dependent child … residing in the same household" (N.J.S.A. 40A:9-22.3(i)). A brother is covered only through the broader test in 40A:9-22.5(d): a "direct or indirect financial or **personal involvement** that might reasonably be expected to impair his objectivity". The question is whether Tucci's recusal standard was applied consistently, not whether a bright-line rule was broken.

**Inference.** ORD 3576 came after the Diamond Spring sale, so the brother's partners' stake in it may have ended. Still, recusing from one matter and voting on another involving the same investors on the same night is worth asking about. **Confidence: Medium** (facts); **Low** (significance).

### 2e. Deeds and NJ business records

Not newly pulled. The repo already cites the Essex County Register instruments for the 2023 purchase (2023076853) and the 2025 sale (2026000770). The Register's search is interactive, and we did not reach new filings for 777 Nutley, LLC or 413 Nutley, LLC. OpenCorporates refused our fetch (HTTP 403), and the NJ business-records service charges for formation documents.

---

## 3. Prior-year reserves swept into the Capital Improvement Fund (replaces `03` C3)

**The rule.** N.J.S.A. 40A:4-59 lets a governing body, "during the first 3 months" of a year, move excess prior-year appropriation reserves to a prior-year reserve or appropriation that is "insufficient to pay the claims authorized or incurred during said preceding year". It bars transfers *from* the Capital Improvement Fund, not *to* it. N.J.S.A. 40A:4-58 allows current-year transfers in the last two months of the year and bars transfers *from* the Capital Improvement Fund (`law_sections`).

**Verified** (`reserve_to_capital_sweeps.csv`):

| Measure | Adopted | Reserves of | To Capital Improvement Fund (line 802) | Statute cited | Audit record | Biggest "from" lines |
|---|---|---|---|---|---|---|
| RES 277-19 | 2019-11-07 | 2018 | $1,375,000 (the whole resolution) | 4-59 | 2019 audit p.102: $1,375,000 | line 8-01-526-200 (group insurance) $700,000; 8-01-522-200 $168,000 (p.31) |
| RES 1-21 (replacing RES 316-20) | 2021-01-05 | **2019** | $500,000 | 4-59 | 2020 audit p.104: $500,000 | Group insurance $500,000 |
| RES 285-21 (read into the minutes; no signed resolution posted) | 2021-11-04 | 2020 | $280,000 of a $1,680,000 transfer ($1,400,000 went to Snow Removal O/E) | 4-59 (the transcript prints "R.S. 48:4-59") | 2021 audit p.105; C-6 p.121: $280,000 | Police S/W $500,000; group insurance $500,000; fire S/W $250,000 (`2021-11-04_minutes_BOC_Minutes_-_11-4-21_6864d8.pdf` pp.30–31) (added 2026-12-29, second review) |
| RES 98-22 | 2022-03-15 | 2021 | $1,500,000 | 4-59 | 2022 audit p.103: $1,500,000 | |
| RES 309-23 | 2023-12-05 | 2022 | $1,500,000 | 4-59 | 2023 audit p.101 reserve line: $1,412,025; **C-6 p.116: $1,709,000 credited from 2022 reserves** (corrected 2026-12-29) | 2-01-138-200 $280,000; 2-01-226-200 $250,000 (p.10–11) |
| RES 327-24 | 2024-11-07 | 2023 | $1,890,000 | 4-59 | 2024 audit p.100 and C-2 p.111: $1,890,000 | Group insurance $450,000; 3-01-138-200 $310,000 (p.4–5) |
| RES 161-25 | 2025-06-17 | 2024 | $2,000,000 | 4-59 | 2025 audit p.99; 2025 AFS p.65: $2,000,000 | Group insurance $600,000; fire S/W $225,000; police S/W $210,000 |
| RES 83-26 | 2026-04-21 | 2025 | ≥ $599,000 of a $2,250,000 transfer (OCR; another $750,000 goes to police & fire pensions) | **4-58** | (2026 audit not yet out) | 5-01-526-200 (group insurance) $770,000; 5-01-308-100 $215,000; 5-01-314-100 $200,000 (p.1–2) |

- Every resolution was introduced by Commissioner Evans (Revenue and Finance).
- **Seven of the eight resolutions** fall outside the 3-month window, or (RES 1-21) move reserves from two years earlier (corrected 2026-12-29, second review: the 2020-reserves resolution is RES 285-21, adopted Nov 4, 2021 and read into the minutes, so all eight are now found; the first pass had "six of the seven found"). RES 1-21 replaced RES 316-20 (Dec 15, 2020), which had cited 40A:4-58 and called the same $500,000 a 2020 budget transfer (`2020-12-15_resolution_Resolutions_19098c.pdf` p.11); the 2020 audit books it as 2019 reserves (C-6, p.120). RES 83-26 cites 40A:4-58, the last-two-months statute, for prior-year reserves in April.
- The audits record each sweep in the schedule of prior-year appropriation reserves, under "Capital Improvements – Excluded From 'CAPS'". **No audit recommendation addresses them** (`reports/audit_recommendations.csv`). Round 1's "no audit mentions them" should read "no audit comments on them".
- The Capital Improvement Fund balance grew from $995,241 (end 2018) to $2,456,766 (2019), $3,080,441 (2020), $3,133,612 (2021), $3,237,296 (2022), $3,858,446 (2023) and $5,037,451 (2024) (C-6 schedules and general capital balance sheets: 2019 audit p.37, 2020 audit p.38, 2023 audit p.35, 2024 audit p.36). In 2025 it received $3.8M ($1.8M from the 2025 budget, $2.0M from 2024 reserves) and paid out $2,915,000 to authorizations, ending 2025 at $5,922,451 (2025 audit C-6, p.117; confirmed 2026-12-29).
- Total moved into the fund from prior-year reserves, 2019–2026: **about $9.9M**. The audits' C-6 schedules record $9,254,000 for 2019–2025 ($1,375,000 + $500,000 + $280,000 + $1,500,000 + $1,709,000 + $1,890,000 + $2,000,000), and RES 83-26 adds at least $599,000 in 2026 (corrected 2026-12-29: round 2 said about $9.5M, using $1.41–1.5M for the 2022 reserves).

**Inference.**
1. **Budget padding pattern.** Every year, inside-cap operating lines end the year with large unspent reserves. Group health insurance was the largest single source in most years ($450,000–$770,000; none in RES 309-23), with salary and many smaller operating lines making up the rest (corrected 2026-12-29: round 2 said the sources were mostly group insurance and salary lines). Those reserves are then moved into a capital fund that sits outside the levy cap and that the Board spends by ordinance. If they had been left to lapse, they would have gone to surplus and shown up in the next budget's surplus and tax-rate math. This is a known way to build a discretionary pool. It is lawful only if the statute's conditions are met. It also bears on the levy-at-cap concern (`03` C8): the cap was reached while operating lines were apparently over-appropriated.
2. **Statutory fit.** 40A:4-59 is for paying the prior year's claims. Moving reserves into the Capital Improvement Fund months after the window is outside its terms on its face. Whether moving inside-CAPS reserves to an outside-CAPS line is allowed at all is a question for the Division of Local Government Services. We did not find a citation either way in this round.
3. **Link to 777.** The fund paid the $1.8M 777 down payment in 2025 and was refilled by the June 2025 sweep.
4. **Innocent explanations.** The Division may have approved these, the auditor may treat them as allowed (the audits record them without comment), or the "4-59" citation may be boilerplate for a lawful capital-fund deposit.

**Confidence: High** (facts, read from resolutions and audits); **Medium** (legal meaning).

---

## 4. Montillo Electric LLC

**Verified.**
- Montillo Electric's own website gives its address as 319 Ridge Rd, Lyndhurst, NJ 07071. Its About page describes owner John Montillo as a Lyndhurst resident, business owner and Lyndhurst Commissioner ([montilloelectricllc.com](https://www.montilloelectricllc.com/), [/about](https://www.montilloelectricllc.com/about)). Nutley's records name "Montillo Electric, LLC, 319 Ridge Road, Lyndhurst" (`business_entities`).
- The LFB's May 30, 2025 Notice of Violation concerned former Lyndhurst Commissioner John Montillo and his company, Montillo Electric, LLC. He served from 2013 to May 20, 2025. The LFB fined $200 and waived it. He did not request a hearing, so the findings are final ([Transparency NJ, Jul 25, 2025](https://transparencynj.com/2025/07/25/former-lyndhurst-commissioner-found-to-have-violated-ethics-rules-but-state-agency-waives-fine-due-to-vague-attorney-conversation/)).
- ELEC lists John Montillo and John Montillo Jr. (employer Montillo Electric) giving only to Lyndhurst slates (2013, 2016–17, 2021). It lists **no gifts to any Nutley commissioner**. Frank Basso Jr. (F. Basso Rubbish Removal, Nutley's solid-waste hauler) gave $250 (Dec 22, 2016) and $300 (Feb 14, 2017) to Montillo's Lyndhurst slate, and Neglia Engineering (a Nutley engineering vendor) gave to Montillo's Lyndhurst slates in 2013, 2017, 2021 and 2025 (`elec_firm_contributions_statewide.csv`).
- Nutley's contracts with the company: RES 321-23 (fair-and-open, electrical services, ≤ $90,000), RES 136-24 (generator project, ≤ $1,124,000), RES 278-24 (extension for 2025) and RES 278-26 (time extension for the generator project). Payments: **$1,148,455** in total. By PO: 24-04261 (generator) $1,015,300; 24-00706 $68,841; 25-00280 $64,314 (`vendor_ledgers_montillo_viridian.csv`).

**Inference.** The identity link is **confirmed** (High). Nutley hired a sitting commissioner of a neighbouring town; RES 321-23 is described as fair-and-open, and the agenda does not say how the generator contract was awarded (corrected 2026-12-29: round 2 said "through public bidding"). Hiring such a firm is lawful. We found no tie to any Nutley official and no gifts. What is left is ordinary due diligence: the generator contract's time extension (RES 278-26) and change orders. **Confidence that there is a Nutley-side impropriety: Low.**

---

## 5. PILOTs, redevelopment and the Prism settlement

**Verified** (agenda items in `data/boc.sqlite3`).
- Financial agreements (tax exemptions with PILOTs): ORD 3346, Kingsland Street Urban Renewal, LLC (2016); ORD 3416/3417, PB-100 and PB-200 Metro Urban Renewal, LLC (2019); ORD 3562, Diamond Spring Real Estate Investment Urban Renewal, Inc. (2024), assigned to Soho Park Realty Urban Renewal by ORD 3576 (2025); ORD 3571, Nutley Town Center Redevelopers Urban Renewal Entity, LLC (2024).
- Redeveloper designations: PB Nutclif Master, LLC (Prism) for Phase IIA (RES 186-18, Aug 20, 2018; RES 273-18, Nov 20, 2018) and, after the settlement, for the Roche Southside Kingsland and Roche Innovation Center plans (RES 188-25, RES 189-25, Jul 15, 2025, AYE 5) (`reports/boc_knowledge_report.md`).
- **RES 141-25 (Jun 3, 2025): "settlement agreement with Prism for the development of the ON3 Campus and the settlement of litigation between Nutley and Prism"** (Tucci aye). **RES 144-25 (Jun 17, 2025): "settlement document with PB Nutclif Master, LLC" for $177,996.71** (`reports/settlements_and_lawsuits.csv`). The resolution text shows who pays whom: the Essex County Construction Board of Appeals had found (Mar 22, 2022) that invoices were improperly charged to PB Nutclif's developer escrow accounts ($127,608.31; a second appeal claimed $52,418.81 more). The Township agreed to refund PB Nutclif $141,893.52 and return $36,103.19 of escrow balances, and to close the escrows. Paid on the Jun 17, 2025 bill list, PO 25-01885 (`2025-06-17_resolution_BOC_Resolutions_-_6-17-25_679cd6.pdf` p.7; `2025-06-17_bill_list_BOC_Bill_List_-_6-17-25_805707.pdf` p.1; added 2026-12-29). The Township's FAQ says the settlement allows a data center among other uses ([Township FAQ via TAPinto, Sep 25, 2026](https://www.tapinto.net/towns/nutley/articles/township-of-nutley-board-of-commissioners-faq-on-potential-data-center); [Patch, Sep 28, 2026](https://patch.com/new-jersey/belleville/data-center-debate-rages-nutley-ex-hoffman-laroche-property-battleground)).
- Inglesino, Webster, Wyciskala & Taylor (redevelopment and litigation counsel) was paid **about $2.89M** ($2,888,198 on lines naming Inglesino; `who_sells_to_whom.md` gives $2,910,500.29 across all name variants) on bill lists from 2016 to 2026, peaking at $525,877 in 2025. O'Toole Scrivo was paid $34,899 (2024), $118,826 (2025) and $122,888 (2026).
- 2025 PILOT receipts listed in the 2025 audit: Seton Hall University Medical School $361,372.60; Nutley Senior Manor $8,347.35; PB-100 Metro Boulevard $54,916.94; PB-200 Metro Boulevard $484,996.85 (`undated_financial_2025_Audit_14b4b2.pdf` p.89). The 2026 budget raises anticipated PILOT revenue to $2,562,000 from $2,162,000, "Increased PILOT billings" (`…Presentation_with_Certified_Tax_Rate_b0b9f4.pdf` p.11).
- **ELEC:** no contribution in the commissioners' committees from any redeveloper entity or from Robert Grogan, John Canella, Charles Gambino, Vitali Feldman, Khristopher Reina or Eugene Diaz. (Corrected 2026-12-29: the check left out Gerard Tucci, the fourth 777 Nutley owner. ELEC lists a Gerard Tucci, employer Newark Pool Co., giving Commissioner Tucci's committees six gifts totalling $2,385, 2012–2016, already in `reports/ownership_links.md`. It is a same-name match; Commissioner Tucci disclosed "Newark Pool Co. DBA Nutley Pool and Spa" as his own business. The gifts came eight or more years before the 2025 purchase.) Diaz (Prism Capital Partners, 310 Kingsland St, Nutley) gives to state-level candidates and committees and to Developers PAC ($7,200 on Apr 13, 2021 and Mar 11, 2022) (`elec_people_contributions_statewide.csv`).

**Inference.** The PILOT concern is now about **billing and settlement terms, not donors**. The audit's own unreconciled-billing finding (`03` C6), the jump in "PILOT billings", the $177,996.71 escrow refund to PB Nutclif (an independent board found Township escrow charges improper; which professionals billed those charges is a new question) and the data-center use all depend on terms we have not seen. **Confidence: Medium.**

Not reached: the financial agreements' texts, PILOT billing ledgers, and the OPRAmachine request noted in round 1. A search for the OPRAmachine request this round returned nothing relevant.

---

## 6. Viridian, threshold crossings and one-bidder awards

**Verified.**
- Nutley's vendor is "Viridian Environmental Consultants, P.O. Box 3009, Upper Montclair" (RES 33-17 and later). P.O. Box 3009 and 7 Oak Place Ste 3, Montclair, are the published addresses of Viridian, Inc. / Viridian Environmental Inc., whose website names **Flint Kinkade** as President ([viridianinc.com/key-personnel](https://viridianinc.com/key-personnel.html)). We did not see ownership percentages.
- Paid **$329,775** over 64 bill-list lines, 2016–2025. **23 change orders.** The original contracts were $2,600–$16,500 (one $44,935). **5 Viridian contracts that started at or under $17,500 were pushed over it** by change orders (the orders that crossed the line: RES 128-18, RES 113-19, RES 279-19 and RES 64-24. RES 128-18 covered two contracts and took both over the line: the Tremont Garage contract to $23,714.00 and the $15,000 groundwater contract at 228 Chestnut St. to $17,727.45. Corrected 2026-12-29, second review: that second part is the order the first pass called missing; `2018-05-15_resolution_Resolutions_2dbe50.pdf` p.3). In all, 15 of the 23 change orders left a contract above the line; the largest contract grew $16,500 → $42,383.75 (RES 82-22) (`viridian_change_orders.csv`, column `crossed_17500_with_this_order`; corrected 2026-12-29: round 2 said 15 change orders crossed the line).
- **No ELEC contribution** from Viridian Environmental or anyone listing it as employer. ELEC's "Viridian" hits are other companies (Colorado, Connecticut) (`elec_firm_contributions_statewide.csv`).
- One-bidder awards (`bid_actions.csv`): Future Sanitation (RES 256-14, $4,734,000; RES 257-14, $78,900), Neal Systems (RES 181-08, $44,698), Smiths Detection (RES 202-09, $29,475), Warnock Fleet (RES 303-09, $25,650) and others. None of these names appears in the commissioners' ELEC data. Future Sanitation's owners are still unknown (`reports/ownership_gaps.md`).

**Inference.** With no donor link, the Viridian pattern is a **procurement question**: were the original anticipated-value certifications sized realistically, or kept under $17,500, which takes them out of pay-to-play disclosure? Environmental work can also plausibly grow once a site is opened up; the change-order resolutions are the place to check the stated reasons. **Confidence: Medium** (facts); **Low** (impropriety).

---

## 7. Other Walsh Act risk patterns in the data

- **Closed sessions:** 553 closed-session entries 2009–2026, peaking at 57 (2017) and 53 (2018), then 20 (2024), 28 (2025) and 17 (2026) (`reports/closed_sessions.csv`). The released minutes for the Prism-litigation sessions of 2024–2025 are the key OPRA item.
- **Settlements:** the largest recorded is the $177,996.71 PB Nutclif Master settlement (RES 144-25), a refund of escrow charges and balances to the developer (§5). Then come RES 322-26 (Murray Paving & Concrete, Emergency Rescue Squad interior, $82,746.61, Nov 5, 2026) and a run of $75,000–$95,000 Inglesino litigation contracts (`reports/settlements_and_lawsuits.csv`). Tax-appeal refunds are small: at most $175,316 in a year (2013) and $49,342 in 2025.
- **Emergency appropriations:** agenda items peak at 14 in 2019 (already in `04`), then 7 (2020), 8 (2021), and 1–3 a year since.

**Confidence: Low–Medium** (context; nothing here stands alone as a concern).

---

## What we could not access this round

- ELEC Form BE / Chapter 271 business-entity filings (no public search found); the R-1 report PDFs themselves (only itemized data).
- OpenCorporates (HTTP 403 to our fetch) and NJ business-entity formation records (paid service), so LLC formation dates and members of 777 Nutley, 413 Nutley, Montillo Electric and Viridian are not confirmed beyond the sources above.
- Essex County Register searches beyond the instruments already in the repo.
- The LFB's Notice of Violation PDF (we relied on Transparency NJ's account of it).
- Minutes of Mar 18 and Sep 2, 2025 (not posted).
- The text of financial agreements, the Prism settlement, and PILOT billing ledgers.
