# Party committees, and the sources taken from the older repo

Twentieth review, December 25, 2026. You asked me to take any needed, verified sources from your older [Nutley-Political-Analysis](https://github.com/Austincarrara/Nutley-Political-Analysis) repo. I checked every source it cites, added the ones that were missing and useful, and followed where they led. None of this proves a rule was broken.

## Answer

The older repo cites 49 sources, apart from map and font links. Thirty were already in our database and two were already used in these reports. I opened and checked 12 new ones. Four are on sites that limit automated reading, and one page is gone. The full list is in [older_repo_sources_checked.csv](data/older_repo_sources_checked.csv).

The new ones led to three findings:

| | Finding | How strong |
|---|---|---|
| NNNN | Commissioners Evans, Scarpelli and Kelly have all been elected to local party committees. Since 2023, State law no longer counts a contractor's gifts to those committees. Our gift data never covered them, so that money has never been checked | Strong on the seats and the law. **No such gift has been found, because nobody has looked** |
| OOOO | Seven of the 12 people on the current Planning Board have been on the ballot for party committee seats | Medium; most are name matches. I found no rule against it |
| PPPP | The signed 2026 police uniform contract gives a different reason for the award than the one read aloud and voted on | Strong on the wording; small in effect |

## NNNN. The party money nobody has checked

**The seats.** A town's party committee is made up of the people elected to the county committee from that town (N.J.S.A. 19:5-2). Primary results show:

| Commissioner | Party | On the ballot for a committee seat | Votes |
|---|---|---|---|
| Thomas J. Evans | Democratic | June 2016, June 2018, June 2024 | 72, 59, 66 |
| Joseph P. Scarpelli | Republican | June 2016, July 2020, June 2024 | 62, 53, 33 |
| John V. Kelly, III | Republican | June 2024 | 43 |

- None of them faced more candidates than there were seats.
- A congressional campaign's supporter list from November 6, 2025 names Evans as "Nutley Democratic Chair". Evans isn't on the June 2026 committee ballot, but the law doesn't require a chair to hold a committee seat. A search summary said Evans was chosen as chair again in June 2026. I couldn't confirm that on the page itself.
- I found nothing in the Board's posted records that mentions these posts.

**The rule that changed**

| Date | What happened | Source |
|---|---|---|
| Dec 4, 2018 | Nutley adopts ORD 3403, introduced by Evans. It limits no-bid contracts for firms that give over $300 a year to "a political committee or political party committee" of Nutley, or over $500 to one of Essex County | `2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf` pp.3–4 |
| Apr 3, 2023 | A new State law removes gifts to "any municipal committee of a political party in that municipality" from the test for no-bid contracts. It also takes party committees off the list of gifts a contractor must disclose, and doubles the yearly limit for giving to a municipal party committee, from $7,200 to $14,400 | P.L. 2023, c. 30 |
| Dec 19, 2023 | Evans introduces ORD 3539 to repeal Nutley's rule. It passes its first vote 5-0 | `2023-12-19_minutes_BOC_Minutes_-_12-19-23_d7ca81.pdf` p.19 |
| Jan 16, 2024 | The repeal is adopted 4-0, with Kelly absent. Evans says "it's eliminating redundancy" | `2024-01-16_minutes_BOC_Minutes_-_1-16-24_68f889.pdf` p.11 |

**Why it matters.** "Redundancy" was only partly right. The local rule was stricter than State law, and it covered party committees that the new State law had just dropped. A firm with a no-bid Township contract can now give up to $14,400 a year to a committee that a commissioner sits on or leads. It doesn't affect the contract, and the firm doesn't have to list the gift for the Township. The party committee itself still reports to the State.

**The gap in our own work.** The election file in this project lists only gifts to the five commissioners' own campaigns. So when I tested ORD 3403 in [finding K](GIFT_LIMITS_AND_OVERSIGHT.md), I didn't test gifts to party committees from December 2018 to December 2022, when Nutley's rule still counted them.

**Against**
- The State changed the rule, not Nutley. ORD 3539 says the State had told towns to repeal local rules like this one.
- Members from both parties voted for the repeal.
- Party membership is lawful, and these seats are filled in public elections.
- I can't show who was on the Democratic committee when the repeal was voted. The 2022 results list no Nutley committee races. Scarpelli's 2020 seat normally ran to 2024.

**What would settle it.** Look up these committees by hand on the State election commission's site, which blocks automated reading: the Nutley Democratic and Republican municipal committees, and the Essex County committees of both parties. Then compare the givers with [shared vendors](../reports/cross_board_audit/05_shared_vendors.csv) and the law firms in [OVERLAP_MAP.md](OVERLAP_MAP.md).

Vendors paid $50,000 or more a year by public bodies may also have to file a yearly statement with the commission, called Form BE. Those are worth checking on the same visit.

## OOOO. Party committee names on the land-use boards

| Board | People who have also been on a party committee ballot |
|---|---|
| Planning Board (7 of 12 names) | Mark Arcuti, chair (R); Carol Tangorra, vice-chair (D); Larry Marchese (R); Walt Smith (R) `[LEAD-UNVERIFIED]`, a common name; Frank Contella, alternate (R); Mayor Kelly (R); Commissioner Scarpelli (R) |
| Zoning Board | Gregory Tolve (R); Patricia Doherty, secretary (D) |
| Rent Leveling Board | Jason Kirk, alternate and the Township's technology chief (D) |
| Library trustees | Brenda C. Sherman (R); Christina Osieja (R) |
| School board | Nicholas Scotti (D) |

Most Planning Board members are chosen by the mayor alone (N.J.S.A. 40:55D-23). Marchese also ran for commissioner in 2024, against the members now in office, and is on the board for 2026. So the seats don't only go to allies.

This is normal in small towns, and I found no rule against holding both. It matters only as background: the Township doesn't publish it, so residents can't weigh it. Votes and years are in [party_committee_overlap.csv](data/party_committee_overlap.csv).

## PPPP. The uniform contract that reads differently after the vote

RES 11-26 (January 20, 2026) extends the Turn Out Uniforms contract for police, dispatchers and crossing guards, up to $168,500.

| Version | Reason given |
|---|---|
| Unsigned draft, from the older repo | "Turn Out Uniforms is the better bidder based on their prices" |
| Read aloud before the 5-0 vote (minutes p.24) | "Turn Out Uniforms is the better bidder based on the prices" |
| Signed and posted (p.6) | The bid "was the most advantageous for the Township" |

- The only change made aloud was Evans's: the money would be "subject to the adoption of the '26 budget" (minutes p.25). The signed copy includes that. It also has a new reason for the award that nobody mentioned.
- **Why it matters.** "Better … based on their prices" is a claim that can be checked against the bids. "Most advantageous" can't be checked the same way. The April 10, 2024 bid prices aren't posted.
- **How unusual is it?** I compared the minutes and signed papers for 60 meetings since 2023. This is the only award where the reason read aloud is missing from the signed papers.
- **Against.** The price, vendor and dates didn't change. The same "better bidder" wording is in the 2024 signed versions (RES 150-24 and RES 359-24). A clerk may simply have tidied the text.
- **Timing.** New uniform bids are due December 29, 2026 (RES 408-26), so this is a good moment to ask for the 2024 prices.

## Checked, and it looks normal

- **Amounts.** In the draft and signed packets for January 20, 2026, every dollar figure matches.
- **Amounts read aloud since 2023.** The few that differ from the signed papers look like slips of the tongue or typing. One example is $177,966.71 read for $177,996.71.
- **Prices not spoken.** The minutes show no price for three contracts: e-ticket software ($45,000, RES 336-25), a sewer repair ($60,821.17, RES 372-25) and the school garbage agreement (RES 112-25). The agenda gave the first two. It didn't give the school price.
- **Mayor Kelly's law firm.** Its own site lists Kelly as a member of Norris McLaughlin, in labor and employment law. I found no Township payment to that firm.

## Records to request

1. By hand, from the State election commission: the four party committees' reports from 2018 on, and Form BE filings for the Township's largest no-bid vendors.
2. From the Clerk: the April 10, 2024 uniform bid tally, and every draft of RES 11-26 with the date of each change. This is now in [Letter 8](ACTION_PLAN.md).

## Limits

- The 2016 and 2018 vote counts come from the Township's unofficial sheets. The 2020, 2024 and 2026 counts come from the county's results site.
- Board members were matched to ballots by name. Ballots don't list job titles.
- My reading of the State law needs confirming. The election commission can answer it.
- I tried to check federal campaign gifts from Nutley. The site's hourly limit stopped me, so that is **not done**.
- I linked the draft resolutions but didn't copy them here, because they include a private person's details.

## Sources outside the voting record

- [P.L. 2023, c. 30](https://pub.njleg.gov/Bills/2022/AL23/30_.HTM), the State's 2023 campaign finance act
- County primary results: [2020](https://results.enr.clarityelections.com/NJ/Essex/104463/), [2022](https://results.enr.clarityelections.com/NJ/Essex/114197/), [2024](https://results.enr.clarityelections.com/NJ/Essex/121716/), [2026](https://results.enr.clarityelections.com/NJ/Essex/126379/)
- Township results: [2016](https://evogov.s3.amazonaws.com/media/20/media/14315.pdf), [2018](https://www.nutleynj.org/election-results/june-5-2018-unofficial-primary-election-results)
- [InsiderNJ, November 6, 2025: Gill campaign launch list](https://www.insidernj.com/essex-county-commissioner-brendan-gill-announces-campaign-for-congress-in-new-jerseys-11th-congressional-district/)
- [InsiderNJ, January 27, 2026: Petracco and Evans endorse Gill](https://www.insidernj.com/press-release/nutley-commissioners-alphonse-petracco-and-thomas-j-evans-endorse-brendan-gill-for-congress-in-nj-11/)
- [Draft resolutions, January 20, 2026](https://evogov.s3.us-west-2.amazonaws.com/meetings/20/resolution/1443.pdf)
- [Norris McLaughlin: John V. Kelly, III](https://norrismclaughlin.com/Attorneys/john-v-kelly-iii/)
- [School district notice on the State Monitor, May 7, 2024](https://www.nutleyschools.org/news/2024-05-07/district-update-may-7th)
- [Cedar Grove council minutes, June 22, 2026](https://cedargrovenj.org/AgendaCenter/ViewFile/Minutes/_06222026-140)
