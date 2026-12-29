# New ways to find ties

Forty-first review, December 29, 2026. Most earlier rounds matched names. This one looks for ties that names miss, tests six new methods on the Township's own files, and lists what to try next.

## Answer

| | Finding | Amount | How strong |
|---|---|---:|---|
| KKKKKKKKK | A Zoning Board member who owns a fence company stepped aside on most fence cases, but the minutes show no recusal on eight that were approved | 33 of 41 with a recusal | On the record; the minutes may leave some out |
| LLLLLLLLL | Seven zoning votes are recorded with more votes than the members listed could cast | 7 votes | On the record; probably record-keeping |
| MMMMMMMMM | The Zoning Board approved nearly every case it decided | 408 of 422 | On the record, for the cases I could read |

**The most useful new method is reading recusals.** When a member steps aside, the member is declaring a possible tie. That is stronger than any name match.

## What I tested

| Method | What it can show | Result |
|---|---|---|
| Recusals since 2016 | Ties members declare themselves | Findings KKKKKKKKK and LLLLLLLLL |
| Zoning results by lawyer and architect | Whether some professionals always win | No edge found. See MMMMMMMMM |
| Shared phone numbers | Two firms run from one office | Nothing new |
| Shared email domains | The same | Nothing new |
| Bonding companies named in bid papers | Contractors with one backer | The posted files don't name them |
| A firm replaced by another at the same odd price | A renamed or related company | Only coincidences |

## KKKKKKKKK. The fence company owner and the fence cases

John Cafone sits on the Zoning Board and owns Artistic Fence, which the Township has paid ([SSSSSS](LIMITS_LIFTED.md#ssssss-firms-tied-to-zoning-board-members)). Homeowners who want a taller or solid fence often need that board's approval.

I found 41 approved fence cases since 2019 where the minutes list Cafone as present.

- **33 show a recusal.** Five of those come from a note covering the rest of that night's cases.
- **Eight show none.** They are from October 2019, September 2020 (two), July 2021 (two), November 2021 (two) and September 2023.
- **On one of the eight, the total seems to include Cafone.** On October 21, 2019 seven members are listed, and the vote is 7-0 (p.4). On another fence case that same night, Cafone stepped aside (p.2).
- **No reason is ever printed.** Cafone also stepped aside on nine cases that weren't mainly about a fence.

**The law.** State law says no member may act "on any matter in which he has, either directly or indirectly, any personal or financial interest" (N.J.S.A. 40:55D-69). Whether owning a fence company counts in every fence case is a question for a lawyer.

**In fairness.** Cafone stepped aside far more often than not, and told the State about the firm. On the other seven, enough other members were present to reach the total without Cafone. I found nothing showing the firm worked for any applicant.

**What would settle it:** the board's recordings, and the contractor named on each fence permit.

## LLLLLLLLL. Votes that don't add up

The minutes give a total, such as 7-0, but usually don't say who voted. I compared totals with the members listed as present. Seven can't be right as written.

| Date | Page where the case starts | Listed | Stepped aside | Recorded vote |
|---|---:|---:|---:|---|
| April 16, 2018 | 3 and 4 | 6 | 0 | 7-0, twice |
| September 16, 2019 | 3 | 7 | 1 | 7-0 |
| October 21, 2019 | 2 | 7 | 1 | 7-0 |
| October 21, 2019 | 2 | 7 | 1, and another "will not vote" | 7-0 |
| November 18, 2019 | 4 | 7 | 1 | 7-0 |
| October 21, 2024 | 10 | 7 | 1 | 7-0 |

**Why it matters.** Either the attendance list is wrong, the total is wrong, or someone who stepped aside was counted. Nobody can tell which from the minutes.

**In fairness.** One missing vote wouldn't change any of these results, and two only postponed a case. The likely cause is a habit of typing "7-0".

**What would settle it:** the recordings. Each set of minutes says the meeting was "voice recorded".

## MMMMMMMMM. The Zoning Board says yes

Of 422 decisions I could read from 2016 to 2026, the board approved 408, or 97%.

| Who appeared | Approved | Denied |
|---|---:|---:|
| Nobody named as a lawyer | 336 | 7 |
| Thomas DiBiasi, the most frequent lawyer | 29 | 2 |
| Robert Gaccione | 12 | 1 |
| Other lawyers | 31 | 4 |

**What it means.** The busiest lawyers did no better than residents who came alone. That is a point against the idea that the right lawyer gets you a yes.

**In fairness.** Most cases are small: driveways, fences, decks. Lawyers get the harder ones. Weak cases are often changed or withdrawn before a vote. I had no other town to compare with.

**Not covered.** Some scans are unreadable, and I could read only two decisions from 2026.

## How strong is a tie?

Use this order when you find one:

1. **The person declared it**, by stepping aside or on a State disclosure form.
2. **A document shows it**, such as a deed, contract or payment.
3. **Two records share an exact detail**, such as an address or phone number.
4. **The names match.** This is only a reason to look further.

Then ask three questions. Who decided? Who gained? Did the tie exist on the date of the vote?

## What to try next

These need records that aren't posted.

| Look at | Why it could work | Where |
|---|---|---|
| Contractors named on building permits | Shows whether board members' firms get work from cases they heard | Records request, [Letter 30](letters/30-owners-seats-disclosures.md) |
| Lenders and signers on deeds and mortgages | Shows who stands behind an LLC | [Essex County property records](https://press.essexregister.com/ProdPRESS/Index.aspx) |
| Bond and insurance certificates | Shows a shared agent or backer behind rival bidders | Bid packets, by records request |
| Subcontractor lists and certified payrolls | Shows losing bidders paid by the winner | [Letter 8](letters/08-road-and-uniform-bids.md) |
| Disclosure forms, year against year | Shows a job, firm or property that appears or disappears near a vote | State disclosure search, by hand |
| Commissioners' calendars and email logs | Shows who met whom before a vote | Records request naming dates and people |

## Limits

- I read computer-made text from scans. I checked the pages behind the votes that don't add up by eye.
- I sorted cases as "fence" by their wording. A fence inside a larger case can be missed.
- I leave out homeowners' names and addresses. The table gives the date and page.

Tables: [`data/zoning_cases.csv`](data/zoning_cases.csv) and [`data/zoning_votes_that_dont_add_up.csv`](data/zoning_votes_that_dont_add_up.csv).
