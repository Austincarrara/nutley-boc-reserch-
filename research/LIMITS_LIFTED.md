# The limits I was working under, and what they hid

Thirtieth review, December 26, 2026. You asked me to review my own rules and adjust them to find everything relevant. I listed every limit in these reports, written or not, and sorted them into two piles.

## Answer

- **I lifted eight limits.** Most were quiet ones: files I never opened, years I never loaded, tapes I never played. Lifting them gave this round its best findings and showed me two published mistakes.
- **I kept two kinds.** I still leave out private people's homes, health and families. And I don't work around websites that refuse automated reading.
- **Neither of those protects the Board.** Nothing here is left out because it would embarrass an official.

## Lifted

| The limit | What it hid |
|---|---|
| I had never played a recording | The Township's site holds audio for 17 meetings with no posted minutes. All are now transcribed. See [MEETINGS_WITHOUT_MINUTES.md](MEETINGS_WITHOUT_MINUTES.md) |
| I took "not posted" at face value | The Board's own later agendas show it approved many of the missing minutes ([NNNNNN](MEETINGS_WITHOUT_MINUTES.md)) |
| Payments began in 2016 | Older bill lists sit inside the minutes files. I read 113 of them: 28,486 payments, $480.7 million, September 2010 to December 2015 |
| 413 property-application files were listed but never opened | Owners, lawyers and architects behind business projects. See QQQQQQ below |
| I read only the commissioners' financial disclosures | Members of other boards list firms the Township pays. See SSSSSS below |
| I tested orders against the State's bid limits | Nutley's own limits were lower until October 2025. See [SUGGESTED_QUERIES_TESTED.md](SUGGESTED_QUERIES_TESTED.md) |
| I matched payments one at a time | One check can pay two orders. That explains the $13,395.75 I had listed as "none found" in the chambers' rescue money |
| I skipped smaller sums | Repeated small orders to one firm can add up to more than a contract. See PPPPPP in the same report |

**How good are the older lists?** Ninety-eight of the 113 come within 1% of their own printed totals, and 64 match to the cent or nearly. Fifteen don't, so treat a missing payment from 2010 to 2015 as "not found", not "not paid". Table: [`data/old_bill_list_totals.csv`](data/old_bill_list_totals.csv).

## Lifted again in December 2026

You asked me to remove limiting information from the rules and findings. I checked the research brief first: its six rules are about proof, and it already allows research on everyone and everything in the public record. The limits left were mine. These are gone:

| The limit | What changed |
|---|---|
| I treated a name match between a board member and a vendor as too weak to follow | I played the recording and confirmed it. See [QQQQQQQQ](OWNERS_SEATS_AND_DISCLOSURES.md) |
| I named appointed board members only when a finding needed it | Members, their seats and their terms are now listed as public officials |
| I took the State's business records as closed to me | The free name search works. See [`data/state_business_registry.csv`](data/state_business_registry.csv) |
| I listed "which commissioners have health coverage" as something I left out | It was never known to me. The forms give only a number |

## Kept, and why

| Still left out | Why |
|---|---|
| Home addresses, health, family events, and what residents said about them | They are private people, or private facts about public ones. It would hurt them and tell you nothing about the Board |
| Links that rest only on a shared surname | They are wrong more often than right |
| Anything covered by the State privacy law for police, judges and prosecutors | The law bars publishing it |
| Websites that refuse automated reading: the State election commission, YouTube downloads, some courts and news sites | Their rules say no. You can read them by hand, and the reports say where |

The full list, with where each public record is, is in [HOW_RELIABLE_IS_THIS.md](HOW_RELIABLE_IS_THIS.md).

## QQQQQQ. The house at 285 Nutley Avenue

One co-owner, Joseph Haines, is an architect whose firm the Township hires. The other is Jeff Blank.

| Date | What happened |
|---|---|
| February 2022 | The owners apply to the Planning Board to split the lot in two. Their lawyer is Thomas DiBiasi, who later represented the owners of 777 Bloomfield Avenue |
| April 21, 2022 | The Historic Preservation Committee unanimously agrees to write to the Planning Board "against subdivision and demolition of that historic house" |
| May 4, 2022 | The Planning Board approves it, 5–1. Then-Mayor Tucci and Commissioner Scarpelli vote yes. The minutes of the hearing don't mention the committee or its letter |
| July 19, 2022 | The Board votes 5–0 to use the house for fire training (RES 202-22). The Township agrees to cover the owners for all claims, including those due to **the owners' own** "negligence, actions and/or inactions" |
| 2022 | The house is demolished |
| March 21, 2024 | Haines and the firm, Dassa-Haines, each give Tucci's campaign $250 |
| November 7, 2024 | The Board hires the firm for its own chambers, up to $38,000 (RES 323-24, sponsored by Tucci) |

**What stands out in the agreement.** The Township pays all legal fees, but the owners have "sole discretion as to the selection of legal counsel". The Township must pay any judgment and add the owners to its insurance. Eight posted resolution pages since 2016 use "hold harmless" wording. Only this one and one other for fire training cover the other side's own negligence. I confirmed the vote on the signed sheet and on the tape.

**In fairness.**
- Houses due to come down are a normal, free training tool for fire departments, and owners often ask for protection.
- The Planning Board decides on zoning rules. I didn't find that the house was a protected landmark.
- The firm had worked for the Township since at least 2010. I found no claim that arose from the training.

**What would settle it:** the committee's letter and what the Planning Board did with it, the signed training agreement, and the insurance certificate.

## SSSSSS. Firms tied to Zoning Board members

| Firm | Board member | Paid by the Township | Named on an agenda or resolution? |
|---|---|---:|---|
| The Delgen Press | Gregory Tolve lists it as income | $259,026.10 in 607 payments since September 2010 | Never |
| Artistic Fence | John Cafone, owner | $60,337.03 in 72 payments since 2010 | Never |

- **The printer.** No single payment was over $5,079, so each stayed far below any limit. But the year's total passed Nutley's $17,500 limit in 2014, 2016 and 2017.
- **The fence company.** In 2026 it was paid $15,317.78, its most since 2012. Cafone gave Tucci $250 on April 9, 2024, and Tucci's department runs the parks.

**In fairness.** Both members told the State about their firms, which is how I found them. The Zoning Board has no say over what the Township buys. It does decide residents' fence cases, and Cafone usually steps aside on those ([KKKKKKKKK](NEW_WAYS_TO_FIND_TIES.md)). I first wrote that the board has no say over fences, which was wrong. Print jobs are many and small, and the limit covers similar purchases, not everything one firm sells. I found no sign that either member took part in a purchase.

**What would settle it:** the quotes for the printing work in 2014, 2016 and 2017, and for the 2026 fence orders.

Table: [`data/board_member_firms_paid.csv`](data/board_member_firms_paid.csv).

## UUUUUU. Two versions of one vote

On January 7, 2025 the Board hired Gaccione Pomaco to defend the Zoning Board against PB Nutclif Master, up to $15,000 (RES 10-25).

- **The case number changed.** The version read aloud and posted for that night gives Docket No. ESX-L-002816-23, which is another plaintiff's case. The signed copy gives ESX-L-6537-21. Nothing posted mentions the correction. The signed copy is only visible because it was posted by mistake under February 4, 2025 ([BBBBBB](WHAT_RESIDENTS_COULD_SEE.md)).
- **The sums differ.** The finance chief certified $2,500 plus $11,250, which is $13,750. The Board approved up to $15,000.

**The firm's earlier role.** From 2020 to early 2023 it represented private applicants before the same Zoning Board. In August 2023 the Township hired it to defend that board. The board's own attorney later listed the firm as income ([NNNNNNNNN](NEW_WAYS_TO_FIND_TIES.md)). It has been paid $24,709.50 since.

**In fairness.** The number was probably a typing mistake that someone caught. The firm's private cases came before the Township hired it. A gap of $1,250 is small.

**What would settle it:** any note of the correction, and a second certificate for the $1,250.

## What the older lists add to earlier findings

- **The Raiders booster club** was already paid before 2016: 144 payments and $304,789.33 since October 2012. It got $39,920.24 in the three years before its first gift to Tucci and $114,521.07 in the three years after. In fairness, the first three include the pandemic, and it got $39,904.23 in 2017 with no gifts. Table: [`data/raiders_by_year.csv`](data/raiders_by_year.csv).
- **Gifts usually came after the payments.** Most firms I could test, including the Searle insurance agency, had been paid for years before their first recorded gift. That weakens any claim that a first gift bought a first job.
- **EOS Energy Ventures** was paid $447,298.51 from December 2010 to August 2015. No agenda or minutes names it, and I couldn't find out what it was. An electricity supplier is my best guess.
- **A phone system** cost $336,750 in March 2014 (Johnston Communications). I found no vote. The firm was on the State-contract list the Board approved in December 2015.

## Checked, and it looks normal

- **Most property applicants have no ties.** I matched the owners, lawyers and engineers in the business applications against gifts and payments. Nearly all had neither. The main exception is DiBiasi, a frequent applicants' lawyer who gave to four commissioners, and I found no Township payments to that firm.
- **A $16,983.36 payment to a developer in May 2024** was a refund of its own deposits on 127 King Street (RES 79-24).
- **The fire engine bought in 2013** and the largest one-off payments of 2010 to 2015 have ordinary explanations.

## Limits that remain

- I opened the business and public property files, not the homeowners' ones.
- The older lists are scans. For 25 of the 346 older payments I cite, the amount isn't clear in the page's text, so check those against the page itself.
- I still haven't tested federal campaign gifts, or school prices against Township prices.

Payments to the firms named here, 2010 to 2015: [`data/old_payments_named_firms.csv`](data/old_payments_named_firms.csv).
