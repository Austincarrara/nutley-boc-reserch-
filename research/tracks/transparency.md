# Transparency, governance, campaign money and conflicts

Written December 28, 2026, as the transparency track of the forty-third review. Branched from `claude/boc-knowledge-base`.

## Executive summary

Most of this track's subjects were already well covered: closed-session notices (MMMMMMM, EEEEE, FFFFFFF, GGGGGGG), missing minutes (NNNNNN), withheld records (WHAT_WAS_WITHHELD.md), donors and pay-to-play (1, R, S, KKK, LLL, NNNN), disclosure statements (TTTTTTTT, VVVVVVVV), Zoning Board ties (QQQQQQQQ, NNNNNNNNN, KKKKKKKKK) and the Government Records Council (GRC) and court rulings (data/oversight_rulings.csv). I didn't repeat that work. I looked for records the project didn't have yet and found three:

1. **The Board's own 2019 closed-session minutes.** These are 21 sessions, released with redactions to a resident through OPRAmachine on December 24, 2019. The project had only the notices. The minutes show what was actually said.
2. **The State's campaign report receipt dates** (`campaign_filings` in the database, from the ELEC history). No report had used them.
3. **The public OPRA request log** at OPRAmachine, which shows 531 requests to the Township.

That gives five new findings. They are ranked here by how much I think they matter, not by the project's score.

| # | Label | Concern | Amount | How sure |
|---|---|---|---|---|
| 1 | ZZZZZZZZZ | In a closed session the Board agreed to stop enforcing part of an ordinance. The ordinance wasn't changed until 287 days later | $100 fee and background check per applicant | Medium. It rests on the Township's own minutes, from a copy on a public site |
| 2 | YYYYYYYYY | State aid, budget cuts and police in the schools were discussed under the heading "contract negotiations", and a State legislator sat in on a closed session | $3,250,000 in State aid; 4 nights | Medium |
| 3 | XXXXXXXXX | Closed minutes record the Board agreeing in private to go ahead with public actions | three decisions | Medium. The 2015 one is quoted by a resident |
| 4 | VVVVVVVVV | Requests for lawyers' bills and for the 2019 closed minutes got no answer on the public request site | 4 requests | Low to medium. Answers may have gone outside the site |
| 5 | WWWWWWWWW | Commissioners' campaign reports came in 7 to 43 days late | 9 reports by 4 commissioners | High on the dates. It matters less |

Nothing here shows money being hidden. These findings are about **process**. Decisions were steered in private, and the records that would let residents check the money (lawyers' bills, closed minutes, donor reports before elections) arrived late or not at all.

## ZZZZZZZZZ. An ordinance suspended in a closed session

The closed-session minutes of May 21, 2019 (RES 147-19) say the Township Attorney "informed the Board that our current solicitation ordinance has been challenged by a law firm". They then say: "After discussion by the Board it was agreed that Mr. Genitempo will review and amend our ordinance as needed. Further, while applications are still required we will suspend the $100.00 and background check requirements." ([released minutes, file 1](https://opramachine.com/request/8622/response/16147/attach/2/RR%20634%2019%20Redacted%20Executive%20Minutes%201.pdf), see data/closed_minutes_2019_released.csv)

The amending ordinance (ORD 3437, Chapter 510, "Peddling, Soliciting and Canvassing") was introduced on February 4, 2020 and adopted on March 3, 2020 (2020-03-03_ordinance_Ord_3437_Adopt_fb4062.pdf). That is 287 days in which a written ordinance wasn't enforced as written, on the strength of an agreement reached in private. I found no public vote or notice in between.

- **What the law says.** The Open Public Meetings Act (OPMA) lets a board discuss litigation in private (N.J.S.A. 10:4-12(b)(7)). Action has to be taken in public (N.J.S.A. 10:4-15). A board changes an ordinance only by ordinance.
- **In fairness.** A law firm had challenged the ordinance. Courts often strike fees and background checks on canvassers. Pausing them on counsel's advice may have avoided a suit and a fee award. Some would call that prudence, not action.
- **What would settle it.** The law firm's letter, the unredacted part of the May 21, 2019 minutes, and any notice given to applicants.

## YYYYYYYYY. "Contract negotiations" that were about State aid and policy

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

## XXXXXXXXX. Agreeing in private, then voting in public

- **March 5, 2019.** A financial adviser and Evans reviewed the ON3 tax-exemption terms for buildings 100 and 200. "After discussion the Board agreed to proceed with the adoption of the ordinances on the evenings agenda." The same session "agreed to introduce a resolution at the March 19th meeting" asking the Planning Board to study the west side of Franklin Avenue from Vreeland Avenue to High Street (the Ciccolini property) for redevelopment. The study RFP followed in January 2020 (RES 16-20).
- **October 16, 2015.** A resident quoted the redacted 2015 closed minutes in an [OPRA request](https://opramachine.com/request/2015_nutley_board_of_commissione). Per the quote, the planner reviewed the draft Phase I redevelopment plan for the medical school site, and "the Board of Commissioner's agreed to introduce the ordinance". I haven't seen the 2015 file itself.
- **In fairness.** The price and terms of a deal may be talked over in private (N.J.S.A. 10:4-12(b)(5) and (7)). Every one of these steps was later voted on in public, and that vote is the action the law counts.
- **Why it matters.** When the public vote only confirms a private agreement, residents' comments come after the decision. This is the pattern WHAT_WAS_WITHHELD.md describes, now in the Board's own words.

## VVVVVVVVV. Lawyers' bills and closed minutes on the public request log

OPRAmachine, a public site that sends OPRA requests and posts the answers, lists [531 requests to the Township](https://opramachine.com/body/nutley_township): 250 successful, 21 "not held" and 29 overdue by the site's count (fetched December 28, 2026). Every request below is in data/opra_portal_requests.csv. Four show no Township answer on the site:

- All attorney invoices from March 15 to December 10, 2020 (sent December 10, 2020)
- The bills for the Inglesino firm in a parking-ticket case (July 29, 2020; only an out-of-office reply)
- Payments to the Inglesino firm for a prosecution (June 30, 2021)
- All 2019 closed-session minutes (April 17, 2020)

The Township had released those same 2019 minutes to another requester on December 24, 2019. Legal bills are public records, with privileged parts blacked out. The Inglesino firm was paid $2,924,227.04 from 2016 to 2026 (data/legal_spending_by_firm.csv).

- **In fairness.** The Township may have answered by email or mail outside the site. The site's status labels are set by the requesters. One frequent requester was in a dispute with Township staff. Nearly half of all requests on the site were marked successful.
- **What would settle it.** The Township's own OPRA log for these four requests.

## WWWWWWWWW. Late campaign reports

These are receipt dates from the ELEC history copy in the database, compared with ELEC's due dates. The 2024 dates are confirmed on [ELEC's 2024 calendar](https://www.elec.nj.gov/pdffiles/reporting_dates/2024_Reporting_Dates.pdf): 29-day report due April 15, 11-day report due May 3, 20-day report due June 3. Earlier years use the same 29, 11 and 20 day rule. Full list: data/elec_report_timeliness.csv.

| Commissioner | Race | Report | Days late |
|---|---|---|---:|
| Evans | 2024 | 29-day pre-election | 21 |
| Scarpelli | 2024 | 29-day pre-election | 14 |
| Tucci | 2020 | 29-day pre-election | 16 |
| Scarpelli | 2020 | 11-day pre-election (received the day before the election) | 10 |
| Scarpelli | 2020 | 29-day pre-election | 7 |
| Evans | 2016 | 20-day post-election | 43 |
| Scarpelli | 2016 | 20-day post-election | 16 |
| Kelly | 2016 | 20-day post-election | 11 |
| Evans | 2016 | 29-day pre-election | 7 |

The 29-day report is the first time voters see a campaign's donors. In 2024 Evans's report arrived 8 days before the election. In fairness, late reports are common, May 2020 fell in the first months of COVID, and reports 1 to 5 days late may reflect weekends. I found no ELEC complaint against any commissioner, but I couldn't search ELEC's case list directly.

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

## Leads I couldn't close

- **ELEC complaints and fines** against the commissioners' committees. ELEC's case search is a form I couldn't query.
- **Local Finance Board ethics decisions** naming Nutley officials. A web search found none, but the Board doesn't post a full index.
- **Closed minutes after 2019.** None are on OPRAmachine. The 2015 file is quoted, not posted.
- **The 2016 and 2020 ELEC due dates** were worked out by rule, not read off ELEC's calendars.
- **Who "Dean Donatelli" in the March 5, 2019 minutes works for.** He is likely the Township's financial adviser, but I haven't confirmed it.

## Limits

The closed minutes come from a copy posted by a private website, not from the Township's site. The text is the Township's own, read by machine from scans, and names and quotes were checked by eye. The redactions hide most litigation and personnel talk. The ELEC dates come from the ELEC history copy already in the database (`campaign_filings`).
