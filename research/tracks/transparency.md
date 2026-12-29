# Transparency, governance, campaign money and conflicts

Written December 28, 2026, as the transparency track of the forty-third review. Round 2 was added December 29, 2026. Branched from `claude/boc-knowledge-base`.

## Executive summary

Most of this track's subjects were already well covered: closed-session notices (MMMMMMM, EEEEE, FFFFFFF, GGGGGGG), missing minutes (NNNNNN), withheld records (WHAT_WAS_WITHHELD.md), donors and pay-to-play (1, R, S, KKK, LLL, NNNN), disclosure statements (TTTTTTTT, VVVVVVVV), Zoning Board ties (QQQQQQQQ, NNNNNNNNN, KKKKKKKKK) and the Government Records Council (GRC) and court rulings (data/oversight_rulings.csv). I didn't repeat that work. I looked for records the project didn't have yet and found three:

1. **The Board's own 2019 closed-session minutes.** These are 21 sessions, released with redactions to a resident through OPRAmachine on December 24, 2019. The project had only the notices. The minutes show what was actually said.
2. **The State's campaign report receipt dates** (`campaign_filings` in the database, from the ELEC history). No report had used them.
3. **The public OPRA request log** at OPRAmachine, which shows 531 requests to the Township.

That gives five new findings. They are ranked here by how much I think they matter, not by the project's score.

| # | Label | Concern | Amount | How sure |
|---|---|---|---|---|
| 1 | TR1 | In a closed session the Board agreed to stop enforcing part of an ordinance. The ordinance wasn't changed until 287 days later | $100 fee and background check per applicant | Medium. It rests on the Township's own minutes, from a copy on a public site |
| 2 | TR2 | State aid, budget cuts and police in the schools were discussed under the heading "contract negotiations", and a State legislator sat in on a closed session | $3,250,000 in State aid; 4 nights | Medium |
| 3 | TR3 | Closed minutes record the Board agreeing in private to go ahead with public actions | three decisions | Medium. The 2015 one is quoted by a resident |
| 4 | TR4 | Requests for lawyers' bills and for the 2019 closed minutes got no answer on the public request site | 4 requests | Low to medium. Answers may have gone outside the site |
| 5 | TR5 | Commissioners' campaign reports came in 7 to 42 days late | 9 reports by 4 commissioners | High on the dates. It matters less |

Nothing here shows money being hidden. These findings are about **process**. Decisions were steered in private, and the records that would let residents check the money (lawyers' bills, closed minutes, donor reports before elections) arrived late or not at all.

## TR1. An ordinance suspended in a closed session

The closed-session minutes of May 21, 2019 (RES 147-19) say the Township Attorney "informed the Board that our current solicitation ordinance has been challenged by a law firm". They then say: "After discussion by the Board it was agreed that Mr. Genitempo will review and amend our ordinance as needed. Further, while applications are still required we will suspend the $100.00 and background check requirements." ([released minutes, file 1](https://opramachine.com/request/8622/response/16147/attach/2/RR%20634%2019%20Redacted%20Executive%20Minutes%201.pdf), see data/closed_minutes_2019_released.csv)

The amending ordinance (ORD 3437, Chapter 510, "Peddling, Soliciting and Canvassing") was introduced on February 4, 2020 and adopted on March 3, 2020 (2020-03-03_ordinance_Ord_3437_Adopt_fb4062.pdf). That is 287 days in which a written ordinance wasn't enforced as written, on the strength of an agreement reached in private. I found no public vote or notice in between.

- **What the law says.** The Open Public Meetings Act (OPMA) lets a board discuss litigation in private (N.J.S.A. 10:4-12(b)(7)). Action has to be taken in public (N.J.S.A. 10:4-15). A board changes an ordinance only by ordinance.
- **In fairness.** A law firm had challenged the ordinance. Courts often strike fees and background checks on canvassers. Pausing them on counsel's advice may have avoided a suit and a fee award. Some would call that prudence, not action.
- **What would settle it.** The law firm's letter, the unredacted part of the May 21, 2019 minutes, and any notice given to applicants.

## TR2. "Contract negotiations" that were about State aid and policy

FFFFFFF found the budget named on closed-session notices. The released minutes show more than that. Four 2019 closed sessions recorded talks on State aid, budget cuts or policy:

| Night | Notice said | Minutes record |
|---|---|---|
| July 16, 2019 | Contract negotiations | The State aid application and the Governor's freeze |
| August 6, 2019 | Contract negotiations; litigation | "the Board agreed to review their budgets for possible cost reductions to offset a significant tax increase" |
| August 20, 2019 | Contract negotiations | State aid talks with the Governor and DCA, and Petracco's proposal for more police in the schools, "which would potentially increase police headcount and property taxes" |
| September 17, 2019 | Litigation; "2019 Municipal Budget Negotiations"; potential litigation | Assemblyman Ralph Caputo "joined this portion of the meeting"; the $3,250,000 award and the budget cuts needed to stay under the cap |

- **What the law says.** None of the nine private subjects covers a budget, State aid, or school policing (N.J.S.A. 10:4-12(b)). In *McGovern v. Rutgers* (2012), the State Supreme Court said significant policy talks belong in public.
- **In fairness.** State aid comes with terms the Township must accept, so the talks can be read as a contract under negotiation. The aid figures were made public when the budget passed. A legislator's presence doesn't by itself break OPMA, but it does make it harder to call the talk privileged.
- **What would settle it.** The unredacted minutes, and a GRC or court reading on State-aid talks.

## TR3. Agreeing in private, then voting in public

- **March 5, 2019.** A financial adviser and Evans reviewed the ON3 tax-exemption terms for buildings 100 and 200. "After discussion the Board agreed to proceed with the adoption of the ordinances on the evenings agenda." The same session "agreed to introduce a resolution at the March 19th meeting" asking the Planning Board to study the west side of Franklin Avenue from Vreeland Avenue to High Street (the Ciccolini property) for redevelopment. The study RFP followed in January 2020 (RES 16-20).
- **October 16, 2015.** A resident quoted the redacted 2015 closed minutes in an [OPRA request](https://opramachine.com/request/2015_nutley_board_of_commissione). Per the quote, the planner reviewed the draft Phase I redevelopment plan for the medical school site, and "the Board of Commissioner's agreed to introduce the ordinance". I haven't seen the 2015 file itself.
- **In fairness.** The price and terms of a deal may be talked over in private (N.J.S.A. 10:4-12(b)(5) and (7)). Every one of these steps was later voted on in public, and that vote is the action the law counts.
- **Why it matters.** When the public vote only confirms a private agreement, residents' comments come after the decision. This is the pattern WHAT_WAS_WITHHELD.md describes, now in the Board's own words.

## TR4. Lawyers' bills and closed minutes on the public request log

OPRAmachine, a public site that sends OPRA requests and posts the answers, lists [531 requests to the Township](https://opramachine.com/body/nutley_township): 250 successful, 21 "not held" and 29 overdue by the site's count (fetched December 28, 2026). Every request below is in data/opra_portal_requests.csv. Four show no Township answer on the site:

- All attorney invoices from March 15 to December 10, 2020 (sent December 10, 2020)
- The bills for the Inglesino firm in a parking-ticket case (July 29, 2020; only an out-of-office reply)
- Payments to the Inglesino firm for a prosecution (June 30, 2021)
- All 2019 closed-session minutes (April 17, 2020)

The Township had released those same 2019 minutes to another requester on December 24, 2019. Legal bills are public records, with privileged parts blacked out. The Inglesino firm was paid $2,924,227.04 from 2016 to 2026 (data/legal_spending_by_firm.csv).

- **In fairness.** The Township may have answered by email or mail outside the site. The site's status labels are set by the requesters. One frequent requester was in a dispute with Township staff. Nearly half of all requests on the site were marked successful.
- **What would settle it.** The Township's own OPRA log for these four requests.

## TR5. Late campaign reports

These are receipt dates from the ELEC history copy in the database, compared with ELEC's due dates. The 2024 dates are confirmed on [ELEC's 2024 calendar](https://www.elec.nj.gov/pdffiles/reporting_dates/2024_Reporting_Dates.pdf): 29-day report due April 15, 11-day report due May 3, 20-day report due June 3. The 2016 and 2020 dates are confirmed on ELEC's calendars too (see Round 2, which corrected three 2016 counts). Full list: data/elec_report_timeliness.csv.

| Commissioner | Race | Report | Days late |
|---|---|---|---:|
| Evans | 2024 | 29-day pre-election | 21 |
| Scarpelli | 2024 | 29-day pre-election | 14 |
| Tucci | 2020 | 29-day pre-election | 16 |
| Scarpelli | 2020 | 11-day pre-election (received the day before the election) | 10 |
| Scarpelli | 2020 | 29-day pre-election | 7 |
| Evans | 2016 | 20-day post-election | 42 |
| Scarpelli | 2016 | 20-day post-election | 15 |
| Kelly | 2016 | 20-day post-election | 10 |
| Evans | 2016 | 29-day pre-election | 7 |

The 29-day report is the first time voters see a campaign's donors. In 2024 Evans's report arrived 8 days before the election. In fairness, late reports are common, May 2020 fell in the first months of COVID, and reports 1 to 5 days late may reflect weekends. I found no ELEC complaint against any commissioner, but I couldn't search ELEC's case list directly (still open; see Round 2).

## Also checked

- **Disclosure statements.** Mayor Kelly's 2023 statement is dated May 23, 2023, 23 days after the April 30 deadline (disclosure_statements in the database). His others were on time or a day late. This is too small to rank.
- **Court cases.** *North Jersey Media Group v. Township of Nutley* (App. Div. 2016, A-3483-14): the [appeals court reversed](https://law.justia.com/cases/new-jersey/appellate-division-unpublished/2016/a3483-14.html) a ruling that the Township had broken OPRA, so the Township won. *Lamond v. Township of Nutley and Alphonse Petracco* (App. Div., A-4491-14): a police sergeant's suit naming Commissioner Petracco ended in [summary judgment for both defendants](https://www.casemine.com/judgement/us/59145ae1add7b049341da9f1), affirmed on appeal. Neither is a concern on the record. Both are listed so readers know they were checked.
- **Settlements voted since 2012.** I found 32 agenda items with "settle". Those not covered elsewhere include RES 144-25 (PB Nutclif, $177,996.71, a tax settlement tied to the Prism litigation) and RES 132-26 (Railroad Management Company, crossing fees; no amount on the agenda). These are leads, not findings.
- **No local ethics board.** In 2021 the Township answered "information not held" when a resident asked for its municipal ethics board. A town may choose not to have one. Complaints then go to the State Local Finance Board.
- **Bid tabulations.** In 2023 the Township told a requester its bid tabulations "do not include unit pricing for each bidder". That fits the posted bid tables.

## Records to request (OPRA drafts)

1. "The unredacted or least-redacted minutes of the Board of Commissioners' closed sessions of May 21, July 16, August 6, August 20 and September 17, 2019, and any closed-session minutes from 2020 to 2026 approved for release."
2. "Any letter or complaint from a law firm in 2019 challenging Chapter 510 (Peddling, Soliciting and Canvassing), and any notice from May 2019 to March 2020 telling applicants the $100 fee or background check was suspended."
3. "All invoices from Inglesino, Webster, Wyciskala & Taylor LLC (and successor firms) paid in 2020, 2021 and 2025, with privileged entries redacted."
4. "The Township's OPRA request log for 2019 to 2021, showing date received, date answered and outcome."
5. "Any memorandum of understanding or agreement with the Department of Community Affairs for 2019 Transitional State Aid."
6. "The settlement agreements under RES 144-25 (PB Nutclif Master, LLC) and RES 132-26 (Railroad Management Company), with the amounts paid or received."

## Leads I couldn't close (round 1)

Round 2 below settles the Donatelli, ELEC due date and closed minutes leads, and narrows the others.

- **ELEC complaints and fines** against the commissioners' committees. ELEC's case search is a form I couldn't query.
- **Local Finance Board ethics decisions** naming Nutley officials. A web search found none, but the Board doesn't post a full index.
- **Closed minutes after 2019.** None are on OPRAmachine. The 2015 file is quoted, not posted.
- **The 2016 and 2020 ELEC due dates** were worked out by rule, not read off ELEC's calendars.
- **Who "Dean Donatelli" in the March 5, 2019 minutes works for.** I guessed he was the Township's financial adviser. Round 2 found he was Special Redevelopment Counsel.

## Round 2 (December 29, 2026)

Austin asked me to review further. This round followed the open leads from round 1. It found five new items (TR6 to TR10), settled three leads (Dean Donatelli's role, the 2016 and 2020 ELEC due dates, and the local ethics board), and corrected three day counts in TR5.

| # | Label | Concern | Amount | How sure |
|---|---|---|---|---|
| 1 | TR7 | Asked for the 2025 Prism settlement resolution, the Township said it had no records. The Board had adopted RES 141-25 approving that settlement, 5-0, on June 3, 2025 | 1 resolution | High on the documents. Why it happened is unknown |
| 2 | TR8 | Commissioner Tucci's name is on the twice-yearly retiree Medicare reimbursement run, at about three times the standard premium. He votes on the bill lists that pay him, while abstaining on other lines | $86,328.00 in 18 payments, 2018 to 2026 | Medium. A name match, and the purpose is worked out from the amounts |
| 3 | TR6 | The only post-2019 closed minutes I found released (June 17 and July 1, 2025) are blacked out down to their headings, including a contract item about a children's mental health service | 2 nights | Medium |
| 5 | TR10 | A vendor's P2P report lists a $2,500 gift to Tucci where his committee shows $1,000. Two small vendor gifts (Pennoni to Scarpelli, Hendricks to Evans) aren't itemized by the committees | $2,500 against $1,000; $150; $200 | High on the filings. Medium on what they mean |
| 4 | TR9 | Two appointees work for law firms the Township paid. Both disclosed it | $35,859.93 and $15,731.86 | High on the facts. It matters little |

## TR7. "No records" of a settlement resolution that is on the Township's site

- **The request.** On August 17, 2026 a resident (Mr. Matesic) asked through OPRAmachine for Ordinances 3589 and 3590 and "any resolution of the Board of Commissioners authorizing or approving the 2025 settlement with Prism Capital Partners or Kingsland Street Urban Renewal LLC" ([request and reply, RR 527-26](https://opramachine.com/request/nutley_on3_kingsland_st_ordinanc)).
- **The reply.** On August 26, 2026 the Township linked the two ordinances and said: "A search of Township files revealed no records of exhibits for these ordinances or any resolutions adopted by the Board of Commissioners as detailed in your request."
- **The record.** RES 141-25, introduced by Mayor Kelly for the whole Board and adopted June 3, 2025, authorizes the Mayor and Clerk "to execute a settlement agreement with Prism for the development of the ON3 Campus and the settlement of litigation between Nutley and Prism in the same or similar form as the Prism/Nutley global settlement agreement provided to the Board of Commissioners on or about June 2, 2025." The Clerk's certified copy records five ayes ([resolutions of June 3, 2025, p.13](https://evogov.s3.us-west-2.amazonaws.com/meetings/20/resolution/1071.pdf); agenda p.4; [minutes p.10](https://evogov.s3.us-west-2.amazonaws.com/meetings/20/minutes/15524.pdf), where redevelopment counsel Josh Zielinski presented it).
- **Two more points.** The Board got the agreement on or about June 2 and approved it June 3, and the resolution approves a "same or similar form", so the final text could differ from what members saw. The posted resolution doesn't attach the agreement. A related item: RES 144-25 (June 17, 2025) approved a $177,996.71 settlement document with PB Nutclif Master, LLC (round 1).
- **In fairness.** The request named "Prism Capital Partners or Kingsland Street Urban Renewal LLC", and RES 141-25 says only "Prism", so a search by those names could miss it. The Township may also have read the request as limited to resolutions about the two ordinances. The agreement itself has been seen by residents: on July 7, 2026 a resident quoted its Section 2.4 at a public meeting (NEWS_AND_BUSINESS_STATEMENTS.md).
- **Why it matters.** A wrong "no records" answer leaves a resident thinking a document doesn't exist. Under OPRA the custodian has to search for what the request reasonably describes.
- **How sure.** High that the reply and the resolution say what is quoted. I don't know how the search was done.
- **What would settle it.** The Township's search record for RR 527-26, a corrected reply, and the executed Prism/Nutley global settlement agreement (OPRA draft 8).

## TR8. A commissioner on the retiree Medicare reimbursement run

- **What the bill lists show.** "MAURO TUCCI" is paid twice a year, in June and December, on the same bill-list pages as a run of individuals paid round amounts. Those amounts are six months of the standard Medicare Part B premium: $891.00 in June 2021 is 6 × $148.50, the 2021 premium ([CMS](https://www.cms.gov/newsroom/fact-sheets/2021-medicare-parts-b-premiums-and-deductibles)), and $1,110.00 in June 2025 is 6 × $185.00, the 2025 premium ([CMS](https://www.cms.gov/newsroom/fact-sheets/2025-medicare-parts-b-premiums-and-deductibles)). Payments of $1,782.00 and $2,220.00 are double those, which fits a retiree and spouse. All 18 Tucci payments are in data/tucci_medicare_run_payments.csv, each with its bill list and page.
- **The amounts.** From 2018 to 2026 the 18 payments total $86,328.00: $10,068.00 (2018), $12,074.40 (2019), $12,103.20 (2020), $13,101.60 (2021), $8,935.20 (2022), $8,668.80 (2023), $4,192.80 (2024), $6,544.80 (2025) and $10,639.20 (2026). On June 15, 2021 his $6,550.80 was the largest individual amount on the page (p.4). On June 3, 2025 his $3,272.40 was 2.9 times the $1,110.00 standard half-year amount. Medicare charges higher-income people an income-related surcharge, and covering a spouse also raises the amount. The bill lists don't say which applies.
- **Is it the commissioner?** The bill lists give only the name. Mauro G. Tucci has sat on the Board since at least 2008 (roll calls, member_terms in the database). His 2020 disclosure statement lists income from the "Township of Nutley" and the "State of NJ PERS" pension. That fits a Township retiree, but I haven't confirmed that the payee is the commissioner and not a relative with the same name.
- **The votes.** On June 3, 2025 the bill list included PO 25-01518, MAURO TUCCI, $3,272.40 (bill list p.4). Tucci voted "Aye, with the exception of Item Number 25-00890, which I abstain on" (minutes p.10). PO 25-00890 is 777 Nutley, LLC. On December 2, 2025 he moved the bills and voted "Aye, with the exception of Item Number 25-04024" (minutes p.5), a payment to Guardian Title Services. That bill list included PO 25-03707, MAURO TUCCI, $3,272.40 (bill list p.5). So he picked out other lines to abstain on, but not his own.
- **What the law says.** The Local Government Ethics Law bars an officer from acting on a matter in which he has "a direct or indirect financial or personal involvement" (N.J.S.A. 40A:9-22.5(c) and (d)). Benefits paid to a whole class of people under a set policy are often treated differently from a personal contract.
- **In fairness.** If he earned retiree coverage through past Township service, the payments may be a benefit owed to him under policy or contract, paid the same way as to every other retiree. Approving the bill list in one vote is routine, and a single abstention may not have seemed needed for a class-wide benefit. Reimbursing income-related surcharges may also be the Township's policy for every retiree.
- **How sure.** Medium. The payments and votes are on the record. The purpose is inferred from the amounts, and the payee is a name match.
- **What would settle it.** The Township's retiree Medicare reimbursement policy, the list of recipients and amounts, and the basis for paying more than the standard premium (OPRA draft 7). Also an LFB advisory opinion on voting on bill lists that include a member's own benefit.

## TR6. The 2025 closed minutes are blacked out to their headings

- **What was released.** In the same August 2026 request, the Township released "RR 526 26 June 17 July 1 2025 Executive Session Minutes Redacted.pdf" on August 31, 2026, saying "Information within the attorney-client privilege, including pending litigation, has been redacted" ([request and replies, RR 526-26](https://opramachine.com/request/nutley_on3_kingsland_st_boc_meet); [the released minutes](https://opramachine.com/request/nutley_on3_kingsland_st_boc_meet/response/158307/attach/2/RR%20526%2026%20June%2017%20July%201%202025%20Executive%20Session%20Minutes%20Redacted.pdf?cookie_passthrough=1)).
- **What is left.** June 17, 2025, "Contract Negotiations": Catherine Carmichial of the Nutley Family Service Bureau and Superintendent Kent Bania "joined the meeting to brief the BOC on a shared contract matters involving mental health services specifically for Kids in Crisis." Then: "They shared that", "The BOC discussed", "Commissioner Evans shared that", "Potential Litigation Mr. Bruno shared that", with everything after each phrase removed. July 1, 2025, Session 1, "Pending Litigation": an executive session "prior to the public comment period related to ordinance 3589 ... and ordinance 3590"; "Mr. Orth briefed" and nothing more. Session 2: "The mayor advised", then nothing.
- **The comparison.** The 2019 minutes the Township released in December 2019 kept full sentences on most items, including what the Board agreed to (TR1 to TR3). Here a contract talk with a nonprofit and the school district is withheld under attorney-client privilege.
- **Search for other post-2019 releases.** On OPRAmachine I found no other closed minutes from 2020 to 2026 released by the Township. The April 17, 2020 request for all 2019 closed minutes is still "Long overdue"; a July 9, 2020 request asking which contract a closed session covered was turned down as not a valid OPRA request ([RR 343-20](https://opramachine.com/request/792020_executive_session)); and the July 21, 2026 closed minutes were held back as not yet approved (RR 526-26). The 2015 request quoting the redacted 2015 minutes is still "Awaiting internal review" with no file posted ([request](https://opramachine.com/request/2015_nutley_board_of_commissione)). Its quoted text adds three more 2015 private agreements beyond October 16: on July 7, 2015 "the Board of Commissioners agreed to proceed with the filing" of a COAH immunity motion; on June 2, 2015 they "agreed that it would be important for Mr. Inglesino to provide a full briefing"; and on July 7, 2015 Evans spoke of using sale proceeds for "a further purchase" for Franklin Avenue parking.
- **In fairness.** On July 1, 2025 the Prism litigation and settlement were real legal matters, and blacking out the lawyers' advice is proper. The mental health item may have included legal advice on the contract. Released minutes only have to leave out what is still privileged.
- **How sure.** Medium. Whether every redaction is proper can't be judged without the text.
- **What would settle it.** A least-redacted copy of the June 17, 2025 contract item and the resulting agreement (OPRA draft 9), and the Board's list of closed minutes approved for release since 2020 (OPRA draft 10).

## TR9. Appointees whose firms the Township paid

I compared every business and income source on the 129 disclosure statements in the database (2020 and 2026 filings, data from DCA) with the 113 vendors in the procurement table (`vendor_spend_by_year.csv`) and with every payee on the bill lists. Most matches were already covered (data/board_member_firms_paid.csv: Delgen Press, Artistic Fence, Dynamic Municipal Consulting, and others) or were false matches. Two were new:

- **Joseph M. Hannon, Rent Leveling Board attorney,** lists Genova Burns LLC as his employer on his 2020 and 2026 statements. The Township paid Genova Burns $35,859.93 from 2019 to 2022 (data/legal_spending_by_firm.csv) as railroad counsel under RES 279-18 and RES 317-19 (up to $15,000 a year each) and RES 49-21, a non-fair and open contract (N.J.S.A. 19:44A-20.5).
- **Brenda C. Sherman, Library Board trustee in 2020,** listed McCarter & English, LLP. The Township paid McCarter & English $2,058.24 in 2021 and $13,673.62 in 2026 (PO 21-00228, PO 26-00800).
- **In fairness.** Both disclosed the tie, as the law requires. Neither post oversees the contracts, and big firms have many clients. The Rent Leveling Board and Library Board are separate from the hiring of railroad or other counsel.
- **How sure.** High on the facts. It matters little. I'm listing it so readers know the cross-check was done.
- **What would settle it.** The pay-to-play and disclosure forms filed with the Genova Burns contracts (OPRA draft 11).

## TR10. Vendors' own ELEC reports against the commissioners' lists

Township vendors with public contracts over $50,000 file a yearly pay-to-play (P2P) statement with ELEC listing their political gifts. I matched ELEC's P2P contribution files for 2019 to 2025 against the 113 vendors in the procurement table, and then against the commissioners' itemized contributor lists (campaign_contributions in the database). Full list: data/vendor_p2p_gifts_vs_committee.csv. Three Nutley vendors' gifts don't match:

- **Pennoni and Scarpelli.** Pennoni Associates, the Township engineer (paid $2,110,620.23 from 2016 to 2026, mostly under non-fair and open contracts), reported $150 on October 27, 2022 to the "Re-Election Fund of Dr. Joseph P. Scarpelli" (P2P statement for 2022, filed March 29, 2023). Scarpelli's committee (ELEC EID 459650) itemizes 37 contributors. All are individuals, some as small as $75, and eight are dated October to December 2022. Pennoni isn't among them, and no refund or adjustment is listed. The ELEC filing history shows that committee's fourth-quarter 2022 report was received June 3, 2024 (campaign_filings).
- **Hendricks and Evans.** Mark Hendricks of Hendricks Appraisal Company (paid $299,960.00 from 2016 to 2026) is reported giving $200 on January 23, 2020 to "Re-Elect Tom Evans Commissioner". Evans's 2020 committee (EID 389430) doesn't itemize it.
- **O'Toole Scrivo and Tucci.** The firm reported that Thomas Scrivo gave $2,500 and Kevin O'Toole $1,000 on March 18, 2024 to the "Committee to Re-Elect Mauro Tucci". Tucci's committee lists $1,000 from each, both dated June 4, 2024 (rows 971 and 972). That's $1,500 less from Scrivo, and a date 78 days later. Their March 16, 2020 gifts ($1,000 each) match on both sides. The firm had held the no-bid contract RES 296-23 since November 21, 2023 (DONORS_AND_CERTIFICATIONS.md, finding S).
- **What matches.** Antonelli Kantor Rivera's gifts to Petracco ($300 on October 19, 2023 and $1,000 on April 3, 2024) match on both sides (finding R).
- **In fairness.** ELEC only requires a committee to name a contributor once the contributor's total passes the itemizing threshold, so a single $150 or $200 gift can lawfully go unnamed in the totals. Gifts of $300 or less from a firm are also within the pay-to-play limit. A firm may report the check date while a committee reports the deposit date. The Scrivo gap could be a mistake on either form, or $1,500 could have been returned or sent to another committee. Gifts to these commissioners from firms that aren't Nutley vendors (for example Chasan Lamparello and Neglia Engineering to Tucci) were left out.
- **How sure.** High that the two sets of filings say what's quoted. Medium on what the gaps mean.
- **What would settle it.** Scarpelli's fourth-quarter 2022 report, and Tucci's 2024 reports with any refunds, viewed on ELEC's site. The ELEC searches need a browser (see the open leads below). ELEC can also be asked to reconcile the Scrivo amount.

## Leads settled this round

- **Dean Donatelli.** He was the Township's **Special Redevelopment Counsel** in the ON3 tax deals. At the public hearing on March 5, 2019 he said, "For the record, Dean Donatelli. I'm Special Redevelopment Counsel for the Township" ([minutes p.91](https://www.nutleynj.org/media/Meetings%20and%20Agendas/Board%20of%20Commissioners/2019/Minutes/BOC%20Minutes%20-%203-5-19.pdf)). Petracco then thanked him: "I know, Dean, you do a lot of the work, and I know John gets a lot of the credit for it" (p.93). "John" is probably John Inglesino, whose firm was redevelopment counsel, but the minutes don't give a surname. Round 1 guessed he was the financial adviser; that was wrong. Since November 2021 he has run his own firm, The Law Office of Dean J. Donatelli, LLC, in Morristown ([profile](https://topline.com/people/dean-donatelli)). ELEC records show him giving Kelly $150 (October 20, 2023) and $125 (January 29, 2024), and Petracco $100 (March 28, 2024) (reports/people_names.csv). I found no Township payment to him or his firm, so pay-to-play limits wouldn't apply.
- **ELEC due dates for 2016 and 2020.** They are now read from ELEC's own calendars ([2016](https://www.elec.nj.gov/pdffiles/reporting_dates/2016_Reporting_Dates.pdf), [2020](https://www.elec.nj.gov/pdffiles/reporting_dates/2020_Reporting_Dates.pdf)). May municipal election 2016: 29-day report due April 11, 11-day due April 29, 20-day post-election due **May 31** (not May 30; May 30 was Memorial Day). 2020: April 13, May 1 and June 1. The May 31 date changes three counts: Evans's 2016 post-election report was 42 days late (not 43), Scarpelli's 15 (not 16), and Kelly's 10 (not 11). Tucci's 2016 post-election report was on time, not a day late. The table above and data/elec_report_timeliness.csv are corrected.
- **No local ethics board.** The Local Finance Board's list of towns with a local ethics board (updated February 14, 2025) doesn't include Nutley ([list](https://nj.gov/dca/dlgs/programs/lfb_docs/localbds.pdf)). Ethics complaints about Nutley officials go to the LFB.

## Leads still open

- **ELEC complaints and fines.** News searches (New Jersey Globe, Insider NJ summaries of ELEC final decisions) named no Nutley commissioner. ELEC's complaint and final-decision search is a form: [https://www.elec.nj.gov/helpfiles/complaints_decisions.htm](https://www.elec.nj.gov/helpfiles/complaints_decisions.htm). The fetch got a 403, and curl got a "Request unsuccessful" page, so it needs a browser. Search each name (Evans, Kelly, Petracco, Scarpelli, Tucci) as Candidate/Committee.
- **Local Finance Board ethics decisions.** The LFB's posted ethics minutes don't name the officials. For example, the [May 13, 2026 minutes](https://www.nj.gov/dca/dlgs/programs/lfb_docs/2026/Minutes/ethics_minutes_05_13_2026.pdf) refer only to "one (1) LGO". A public search can't settle this, so OPRA draft 12 asks DCA directly.

## Records to request, round 2 (OPRA drafts 7 to 12)

7. "The Township's policy, ordinance, resolution or contract terms for reimbursing retirees' Medicare premiums; a list of recipients and amounts paid from 2018 to 2026 (names may be limited to those paid with public funds); and the basis for any reimbursement above the standard Part B premium, including for payments to Mauro Tucci (PO 21-01446, 25-01518, 25-03707)."
8. "The Prism/Nutley global settlement agreement approved by RES 141-25 on June 3, 2025: the version provided to the Board on or about June 2, 2025 and the executed version, with exhibits. Also the record of the search made in response to OPRA request RR 527-26."
9. "The least-redacted minutes of the June 17, 2025 closed session item on the shared contract for mental health services (Kids in Crisis) with the Nutley Family Service Bureau and the Board of Education, and any agreement or resolution that resulted."
10. "Any resolution or list showing which Board of Commissioners closed-session minutes from 2020 to 2026 have been approved for public release, with the dates of release."
11. "The contracts, pay-to-play certifications (Form C-271 or equivalent) and business entity disclosures filed by Genova Burns LLC under RES 279-18, RES 317-19 and RES 49-21."
12. To the Department of Community Affairs, Local Finance Board: "Any complaint, Notice of Investigation, Notice of Violation, Notice of Determination or advisory opinion under the Local Government Ethics Law naming an officer of the Township of Nutley, from 2012 to 2026."

## Limits

The closed minutes come from a copy posted by a private website, not from the Township's site. The text is the Township's own, read by machine from scans, and names and quotes were checked by eye. The redactions hide most litigation and personnel talk. The ELEC dates come from the ELEC history copy already in the database (`campaign_filings`).

## Round 2 addendum: ELEC browser check (December 29, 2026)

The ELEC records were checked by browser on njelecefilesearch.com. The files are saved in /workspace/elec-reports/ on the research computer and are not in the repo.

- **Complaints and final decisions** (https://www.njelecefilesearch.com/SearchComplaintsDecisions): no records for Petracco, Scarpelli, Tucci, Thomas Evans, John Kelly, or any Nutley committee, across all entity types, document types and years. A search by the Nutley location also returned nothing.
- **TR10 / PR1, Pennoni to Scarpelli:** the 2022 Q4 report of the Committee to Re-elect Joseph P. Scarpelli for Commissioner (ELEC ID 459650, received 06/03/2024) does not list Pennoni by name. It reports $19,396 in monetary contributions of $200 or less without naming the donors, and $0 in refunds. A $150 gift would fall inside that unnamed group, so this report neither confirms nor contradicts the Pennoni statement. Only the committee's itemized deposit records (OPRA/ELEC request) can settle it.
- **TR10, O'Toole Scrivo to Tucci:** Tucci's 2024 Q3 report (2028 cycle, ELEC ID 466182, received 10/10/2024) lists Kevin J. O'Toole $1,000 and Thomas P. Scrivo $1,000, both dated 06/04/2024 with employer Otoole Scrivo LLC. It shows no refunds in any of the six 2024 reports checked. The firm's pay-to-play statement reports Scrivo $2,500 and O'Toole $1,000 on 03/18/2024. The gap of $1,500 for Scrivo and the 78-day date difference remain unexplained by the committee's filings.
- **TR10, Hendricks to Evans:** Evans's 2020 R-1 reports (ELEC ID 389430) are not online, since ELEC says pre-2021 reports must be requested from ReportRequest@elec.nj.gov. The contribution database shows no Hendricks entry, but small gifts are mostly grouped, so this is unresolved.
