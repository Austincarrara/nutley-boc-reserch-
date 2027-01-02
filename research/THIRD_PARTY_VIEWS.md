# What outsiders say about the Board and its members

Researched December 25, 2026, as part of the twenty-seventh review. I looked for people and offices outside Town Hall that have judged the Board or one of its five members, then tested what they said against the records.

## Answer

There is no single independent review of the Board. What exists falls into four groups:

- **Credit analysts** are favorable about the Township's finances.
- **The State** ruled against Commissioner Evans in a personal pension case.
- **News coverage** is mixed. The hardest stories are about Commissioner Petracco's dispute with the police unions around 2013.
- **A resident-run newsletter** reports on 2026 meetings. Its vote counts matched every official count I could check.

| | Finding | Amount | How strong |
|---|---|---:|---|
| NNNNN | The Township Attorney attended the State pension board meeting on Evans's personal pension case. Evans later introduced and voted for contracts for that attorney's firm | $210,500 in five contracts after that meeting | Strong on the dates; who paid for the pension work isn't recorded |
| OOOOO | Nutley's effective property tax rate fell less than in most neighboring towns, and passed Bloomfield's in 2025 | 2.426 against 2.391 | Strong on the rates; the Board controls only part of the bill |

## Each member at a glance

| Member | Favorable or neutral | Critical | How far I could check |
|---|---|---|---|
| **Kelly** (mayor) | Patch profiles of the youngest mayor and of Kelly's military deployment | I found none by an outside body | Search summaries only |
| **Evans** | Moody's praised the finances Evans's department runs | The State pension board denied Evans's claim, citing "the unreasonable 10-year delay" | Read in full |
| **Tucci** | A Relay for Life honor | In 2016 an objector called managing Belleville while serving in Nutley a "conflict of interest" | Search summary; the dates fit [CONNECTIONS.md](CONNECTIONS.md) |
| **Scarpelli** | Little found | I found none by an outside body | See the warning below |
| **Petracco** | A business leader award | Police unions, lawsuits and a $2.5 million claim, 2013 to 2016 | Minutes confirm the dispute and a claim; I haven't seen how the cases ended |

> **Don't mix up two people.** Joseph **C.** Scarpelli, a former mayor of **Brick Township**, admitted taking bribes in January 2007. That isn't Nutley's Joseph **P.** Scarpelli. A quick web search can blend the two.

## NNNNN. The pension case and the Township Attorney

**What the State decided.** Evans joined the Board in June 2003. Joining the State pension was optional then, and a 2007 law ended the option. Evans said a Township payroll employee failed to send in the form. The pension board refused to backdate the enrollment in 2016 and 2017. An appeals court sent the case back in July 2018. The board refused again that October, saying Evans "failed to exercise due diligence in correcting any alleged mistake".

**Why it matters here.** Alan Genitempo was the Township Attorney.

| Date | Event | Source |
|---|---|---|
| Feb 10, 2016 | "Mr. Genitempo inquired regarding your eligibility" | State letter |
| May 17, 2016 | The Board reappoints Genitempo as Township Attorney. Evans votes yes | RES 142-16 |
| Sep 21, 2016 | State minutes list as present "Thomas Evans; Alan Genitempo, attorney" | Pension board minutes |
| Dec 29, 2016 | Evans introduces and votes for two contracts for Genitempo's firm: $15,500 and $75,000 | RES 353-16, 355-16 |
| Dec 19, 2017 | Two more: $60,000 and $10,000 | RES 286-17, 287-17 |
| Dec 4, 2018 | One more: $50,000 | RES 293-18 |

Those five contracts total $210,500. A sixth, RES 169-16 for $15,000, came in June 2016, between the inquiry and the meeting.

**The question.** Was this private legal work for Evans, or Township work? If it was private, who paid, and was it disclosed before the votes? If it was Township work, who approved it? State ethics law bars an official from acting on a matter where the official has an interest that "might reasonably be expected to impair" judgment (N.J.S.A. 40A:9-22.5).

**Facts against**

- The Township had its own stake. The claim was that a Township employee made an error.
- The minutes don't say whom the attorney represented.
- A part-time Township Attorney may have private clients.
- Evans had introduced this firm's contracts before the case, in 2015.
- I found no bill, payment or resolution that mentions the pension case. That could mean no public money was used.

Genitempo is now the Municipal Judge. The full timeline is in [`data/pension_case_timeline.csv`](data/pension_case_timeline.csv).

## OOOOO. Property tax rates next to other towns

The State publishes an "effective" tax rate for every town each year: the tax bill as a share of market value. The Township has no hand in these tables.

| Town | 2016 | 2025 | Change |
|---|---:|---:|---:|
| Bloomfield | 3.654 | 2.391 | −34.6% |
| Montclair | 3.053 | 2.160 | −29.2% |
| Glen Ridge | 3.091 | 2.257 | −27.0% |
| Belleville | 3.658 | 2.710 | −25.9% |
| **Nutley** | **3.062** | **2.426** | **−20.8%** |
| Verona | 2.664 | 2.216 | −16.8% |
| West Orange | 3.642 | 3.080 | −15.4% |
| Cedar Grove | 2.117 | 1.943 | −8.2% |

- Nutley's rate had the 10th biggest drop among Essex County's 22 towns.
- It had the 10th highest rate in 2016 and the 8th highest in 2025.
- 2025 is the first year in the ten that Nutley's rate was above Bloomfield's.

**Facts against.** The rate covers school, county and town taxes, and the Board sets only about a third. It also falls when home prices rise, so a bigger drop elsewhere may only mean prices rose faster there. All 22 towns are in [`data/essex_tax_rates.csv`](data/essex_tax_rates.csv).

## Moody's: favorable, but not an audit

| Date | What Moody's said |
|---|---|
| October 14, 2016 | "very strong credit position", with "an exceptionally low debt liability with a sizeable pension burden" |
| April 5, 2018 | Aa2. "strong and stable reserves" and "somewhat above-average for the rating category reliance on state aid" |
| March 24, 2021 | Aa2. It "relied upon the truth, accuracy, and completeness of the information supplied by you" |

This fits the audits: savings are strong and the pension debt is large. A rating measures the chance that lenders get repaid. It doesn't test contracts, bidding or conflicts of interest. I found no full rating report after 2021.

## The newsletter: useful, with care

"Nutley NJ Government Throughline" covers each 2026 meeting. It says its posts are "Generated by AI from the official meeting agenda and recording, then reviewed by a human editor before publication."

**How I tested it.** I compared 225 vote counts from 17 meetings with the official ones on file ([table](data/newsletter_votes_2026.csv)).

| Result | Votes |
|---|---:|
| Matches the official count | 114 |
| Doesn't match | 0 |
| No official count on file | 111 |

Twenty-three of the 114 weren't unanimous, so it isn't just repeating "5-0". It may have used the same posted resolutions I did, so this isn't fully independent proof. It also links recordings of 19 meetings since April. Fifteen of them have no minutes on file, so **the recordings are the best way to fill the gap** ([list](data/meeting_recordings_2026.csv)).

**What it answers.** These come from the newsletter alone and still need the official record:

| My open question | What the newsletter reports |
|---|---|
| Did the new water and sewer rates pass on December 15? | **No. They were tabled.** They were introduced again on December 31, 5–0, with changes. The final vote is January 19, 2027 |
| Did the $1,030,000 garbage cart ordinance (ORD 3610) pass? | **No. It was rescinded 5-0 on May 5**, and ORD 3613 for $270,000 replaced it |
| Did the emergency roof ordinance (ORD 3609) pass? | Yes, 5-0 on April 7 |
| Did the two rescue-money ordinances (ORD 3630, 3631) pass? | Yes, 3-0 on December 3, with Tucci and Kelly absent |

It doesn't answer the main rescue-money question: which contract signed by December 31, 2024 covers the soil cleanup.

**A warning about sewer bills.** It reports that on November 5 officials said sewer bills could rise about $540 per household next year because of new rules on PFAS, a group of long-lasting chemicals. That was an early figure, and I haven't confirmed it.

## Petracco and the police, 2013 to 2017

**What news sites reported.** I could read only search summaries of these stories. In 2013 the unions accused then-Mayor Petracco of blocking a captain's promotion to chief. The captain filed a $2.5 million claim. A sergeant's separate suit against the Township and Petracco was dismissed in 2015 and appealed. A blog said a retired officer settled a suit against Petracco for $40,000.

**What the Township's records show**

- On July 16, 2013 the captain's lawyer told the Board that a claim notice had been filed in April (pp.27–28).
- On June 18, 2013 the Township's lawyer said there were "not five lawsuits but there are five threatened lawsuits" (p.47).
- Petracco said hiring a civilian director "would save over $100,000", and also "I'm willing to compromise" (July 16, 2013, p.53).
- The captain did become chief, and Petracco later said the two had "worked really diligently" together (March 7, 2017 minutes, p.7).
- In March 2017 the Board settled two union complaints. It also dropped a claim that officers had been overpaid $86,385. See [TTTTT](PAYROLL_AND_CASH_CHECK.md#ttttt-the-police-settlement).

I found no Board vote on the $40,000 or on the captain's claim. An insurer may have handled them.

## Searched, and nothing found

- A State Comptroller report on Nutley
- A criminal charge, ethics ruling or federal verdict against any sitting commissioner
- A current independent ranking of Nutley's government or quality of life

These searches were thin. "Nothing found" isn't proof that nothing exists.

## Records to request

1. Who engaged and paid Alan Genitempo for the 2016 to 2018 State pension matter, and any conflict disclosure. This is Letter 18 in the [action plan](ACTION_PLAN.md).
2. The outcome and cost of police lawsuits and claims from 2013 to 2017, including any paid by an insurer.
3. The most recent Moody's or S&P rating report.
4. Recordings of the 15 meetings in 2026 that have no posted minutes.

## Limits

- Several news sites don't allow automated reading. For those I saw only search summaries, and the table marks each one.
- The State campaign finance and disclosure sites also block automated reading.
- I left out the names of police officers, private people and family members.
- Reading the ethics law is mine and needs a lawyer.

Every outside view, with how I read it and how it tested, is in [`data/third_party_views.csv`](data/third_party_views.csv).

## Sources

- State pension board: [final decision, October 2018](https://nj.gov/www.nj.gov/treasury/pensions/documents/board-agendas/fads/fad-evans-pers-0918.pdf), and minutes for [September 2016](https://nj.gov/treasury/pensions/documents/board-agendas/pers/pers0916.pdf), [December 2016](https://nj.gov/treasury/pensions/documents/board-agendas/pers/pers1216.pdf) and [September 2018](https://nj.gov/treasury/pensions/documents/board-agendas/pers/pers0918.pdf)
- State tax rate tables: [2016](https://www.nj.gov/treasury/taxation/pdf/lpt/gtr/2016taxrates.pdf) and [2025](https://www.nj.gov/treasury/taxation/pdf/lpt/gtr/2025taxrates.pdf)
- Moody's: [October 2016](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Investors%20Rating/PFG_IssuerComment_Report_Final_20161014161157.pdf), [April 2018](https://evogov.s3.amazonaws.com/media/20/media/136431.pdf), [March 2021](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Investors%20Rating/Moodys%20Investors%20Service%20Report%20-%20March%2024%202021.pdf)
- Newsletter: [December 15 meeting](https://nutleynjgovthruline.substack.com/p/600000-tech-overhaul-cleared-first), [December 3](https://nutleynjgovthruline.substack.com/p/soil-cleanup-funding-behind-public), [May 5](https://nutleynjgovthruline.substack.com/p/nutley-tax-bill-up-322-full-budget), [April 7](https://nutleynjgovthruline.substack.com/p/nutley-tax-bill-up-340-a-year-board)
- Read only as search summaries: The Observer, [June 2013](https://www.theobserver.com/2013/06/19/nastiness-in-nutley-police-department/), [July 2013](https://www.theobserver.com/2013/07/24/nutley-cops-mayor-battle-it-out/) and [January 2016](https://www.theobserver.com/2016/01/26/pay-still-unsettled-tucci-settling-into-job/); [the 2016 appeal](https://law.justia.com/cases/new-jersey/appellate-division-unpublished/2016/a4491-14.html)
- [Justice Department on the Brick Township mayor](https://www.justice.gov/sites/default/files/usao-nj/legacy/2013/11/29/scar0108rel.pdf)
