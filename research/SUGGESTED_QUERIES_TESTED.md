# The five suggested queries, tested

Thirtieth review, December 26, 2026. You sent five database queries another AI suggested. I ran each one, fixed it, and used the results as a guide for reading the records by hand.

## Did they help?

**Yes, once fixed.** All five fail as written, because they use column names this database doesn't have. The second one led to the best new purchasing lead of this round. The other AI's bid limits also needed correcting.

| # | The idea | As sent | What I changed | Useful? |
|---:|---|---|---|---|
| 1 | One vendor, several small orders in a month, together over the limit | Error. With names fixed, 381 hits, mostly routine bills | Group by order number, because orders are often paid a year apart | **Yes.** 15 groups from 9 vendors held up. See XXXXXX |
| 2 | One vendor, small payments, large yearly total | Error. With names fixed, 300 hits led by insurers and lawyers | Count larger orders by the year they were placed, and ask whether any vote names the vendor | **Most useful.** See PPPPPP |
| 3 | Agenda items with words like "change order" or "sole source" | Error | Separate flags, and leave out "emergency temporary budget" | **As an index only.** Two of its three "extraordinary services" hits were false. One praised a crew team's "extraordinary" season |
| 4 | Bill lists that don't add up | Error | Compare the printed total with the lines | **Already done.** An earlier round repaired these, and 246 of 257 lists now match |
| 5 | Vendors who also gave to campaigns | Error | Add up payments before joining the gifts, and drop individuals | **Needs care.** As written it counts a firm's payments once per gift, so ShopRite's total came out up to 10 times too high |
| 6 | Mine: two vendors with neighboring order numbers, together over the limit | | | **Yes.** 37 pairs since 2015, and only one pair of vendors comes back |

The corrected queries are in [`suggested_queries.sql`](suggested_queries.sql). They're a place to start looking, not a list of wrongdoing: most rows have an ordinary explanation.

**The right limits.** The note you were given used the State's maximums. A town may use those only if its board votes for them. Nutley's own limits were lower:

| Orders placed | Nutley's limit | Why |
|---|---:|---|
| Before November 8, 2017 | $17,500 | No higher limit had been voted |
| November 8, 2017 to September 2025 | $30,000 | RES 237-17. Evans called it temporary: "We'll evaluate this at the first of the year". I found no later vote until 2025 |
| Since September 16, 2025 | $53,000 | RES 262-25, voted October 7, 2025 and dated back three weeks |

Under the limit, no public vote is needed. The Township must ask for two quotes if practicable, and keep them with the payment voucher (N.J.S.A. 40A:11-6.1). So the quotes are the record to ask for.

## PPPPPP. Three orders to one builder, beside a supplier's, partly on the chambers' rescue money

In 2024 the Parks department gave Manor Construction Services three orders totaling **$66,925**. Each was under Nutley's $30,000 limit. No agenda, resolution, notice or minutes on file names the firm.

| Order | Placed between | Vendor | Amount | Paid | First charged to the chambers' rescue money? |
|---|---|---|---:|---|---|
| 24-01428 | May 7 and 21, 2024 | Manor Construction | $24,400.00 | August 6, 2024 | Not shown |
| 24-02130, 24-02235 | June 18 and July 16 | National Business Furniture | $13,395.75 | August 6, 2024 | **Yes** |
| 24-02374 | July 16 and August 6 | Manor Construction | $17,850.00 | October 15, 2024 | **Yes** |
| 24-02375 | the next number | Viola Brothers, building supplies | $20,538.66 | October 15, 2024 | Not shown |
| 24-04140 | December 3 and 17 | Viola Brothers | $23,748.08 | February 4, 2025 | Not shown |
| 24-04141 | the next number | Manor Construction | $24,675.00 | April 1, 2025 | **Yes** |

- **The pairs cross the limit.** Manor and Viola together come to $38,388.66 in the summer pair and $48,423.08 in the December pair.
- **It's unusual.** Since 2015 I found 37 pairs of different vendors with neighboring orders that crossed the limit together. Manor and Viola is one of only two pairs that repeat. The other is a yearly nonprofit grant next to a yearly garbage refund.
- **The last pair came just before a federal deadline.** Rescue money had to be committed by December 31, 2024.
- **Then the charge was moved.** In March 2026 the Board moved $176,320.28 off the rescue account, including two of the Manor payments and the furniture (RES 47-26). It said they "were recorded incorrectly". That was two months after it hired a different builder for the chambers. See [X](PURCHASING_AND_GRANTS.md).

**The law.** Work that is "single in character" can't be "divided, so as to bring it or any of the parts thereof under the bid threshold". And "all of the goods or services requisite for the completion of such contract shall be included in one contract" (N.J.S.A. 40A:11-7).

**In fairness.** These may be separate jobs, and buying labor from one firm and materials from another isn't banned by itself. Viola may be covered by a State or co-op contract. The correction was voted at a public meeting. I found no gifts from Manor. Viola gave Petracco $2,500 in March 2016, and Tucci runs Parks.

**What would settle it:** the quotes, orders and invoices for the seven orders. They'd show what was built, where, and whether it was one job.

## XXXXXX. Matching and back-to-back orders

| Firm | Department | What the bill lists show | Limit then |
|---|---|---|---:|
| J & B Ceramic Tile | Public Works | Two orders for exactly $16,775.00, both paid within three weeks in 2016: $33,550 | $17,500 |
| The Kennedy Companies | Public Works and Water | Three orders in 2023, one of them $110 under the limit: $77,698 | $30,000 |
| East Coast Emergency Lighting | Public Safety | Two orders in a row for exactly $15,691.85 each: $31,383.70. A year later, with the limit raised, one order for exactly $31,383.70 | $30,000 |
| Franklin Floors | Parks | Three orders within five numbers in 2020: $31,855 | $30,000 |
| Jen Electric | Public Safety | Five orders within five numbers in 2023: $37,731.65 | $30,000 |
| G&C Electronics | Parks | Two orders in a row in 2020: $32,600 | $30,000 |
| Performance Trailers | Public Works | Two orders in a row in 2022: $36,352.69 | $30,000 |
| G.W. Verzi | Not shown | Two orders in a row in 2012: $29,300 | $17,500 |

None of these purchases is named in a public vote I could find. The table shows the clearest cases. All 15 back-to-back groups are in [`data/back_to_back_orders.csv`](data/back_to_back_orders.csv). J & B and Kennedy placed their orders further apart, so they are in [`data/repeat_orders_by_year.csv`](data/repeat_orders_by_year.csv), and Verzi's are in the [older lists](data/old_payments_named_firms.csv).

**This corrects an earlier statement.** I had written that I found no sign of orders being split to stay under the bid limits. Overall that still holds in one way: orders don't pile up just below any limit. But these groups are each under the limit and together over it, so the flat statement was too strong.

**In fairness.**
- One order per truck or per site is normal. East Coast fits lights to police cars, and it was on the State-contract list the Board approved on December 1, 2015.
- Kennedy sells pipe, and may be on a State or co-op contract.
- J & B's twin orders, 16-02223 and 16-02800, could be two rooms. They could also be one bill paid twice.

**What would settle it:** the quotes and invoices, or a State contract number. For J & B, compare the two invoices.

## RRRRRR. The 537 Franklin demolition firm's earlier order was $13 under the limit

| Date | Payment to Caravella Demolition | |
|---|---:|---|
| May 5, 2020 | $29,987.00 | $13 under the $30,000 limit. Parks |
| December 1, 2020 | $4,950.00 | Parks |
| November 30, 2021 | $175,000.00 | The no-bid emergency demolition of 537 Franklin Avenue (RES 200-21) |

No vote or notice on file names the firm before August 2021. I couldn't find what it did in 2020. **A guess, not a fact:** the Township's old bike shop building was cleared around then ([MMMMMMMM](FRANKLIN_AVENUE_LAND.md)).

**In fairness.** About as many orders fall just above Nutley's limits as just below them, so one price near the line proves little. A price can also be negotiated down to fit.

**What would settle it:** the 2020 quotes, order and invoice.

## VVVVVV. The purchasing contractor was hired for three years as a "professional service"

After the purchasing agent retired, the Board hired Dynamic Municipal Consulting to run purchasing (RES 247-25, September 16, 2025). The contract runs "for a three-year term" at $1,500 a month. State law says professional-service contracts may run "for a period not exceeding 12 consecutive months" (N.J.S.A. 40A:11-3).

- The agenda printed the term as "September 16, 2025 through September 15, 2025", so readers couldn't tell it was three years.
- In October 2026 the Board voted again, for 2027 only, up to $18,000 (RES 275-26). It may have been fixing this.

**In fairness.** The sum is small. Evans said contracting out saved "over $100,000", and the pay range for the job supports a large saving. Lawyers may read the 12-month rule as not applying to a purchasing agent's appointment.

**What would settle it:** the signed contract, and the State's view of the term.

## Checked, and it looks normal

- **Advanced Enterprises Recycling, $725,905.39 since 2021, never named in a vote.** This was the biggest hit in query 2. The county sends all of Essex County's bulky waste to this one Newark plant and sets the price. Fifty-two of its 68 bills are exact tons at the county's published price for that year, so no Township bid was needed ([county notice](https://www.ecuanj.com/wp-content/uploads/2026/09/Public-Notice-Tip-Fee-Hearing2027.pdf), [`data/bulky_waste_bills.csv`](data/bulky_waste_bills.csv)). It's a good example of why these hits need reading.
- **Orders don't bunch under the limit.** In steps of 5% from 75% to 125% of $30,000 the counts fall smoothly: 39, 28, 21, 21, 28, then 19, 17, 11, 15, 12.
- **No department stands out** for orders just under the limit.
- **"Sole source" items** are mostly software and the police e-ticket system, and were voted in public.
- **While the purchasing job was vacant** in September 2025, the limit may have dropped back to $17,500 (N.J.A.C. 5:32-4.4). I found one job to ask about: $29,800 of building work by JB General Contracting, done without a purchase order and approved afterwards (RES 263-25, October 7, 2025). I can't tell what day it was ordered.

## Limits

- Order dates are worked out from order numbers, so they can be off by a week or two.
- The bill lists don't say what was bought. "Together over the limit" doesn't show it was one job.
- "Not named" means I found no page naming the firm in the agendas, resolutions, notices and minutes on file.
- Results of the queries include private people's names. I published only firms.

Tables: [`data/repeat_orders_by_year.csv`](data/repeat_orders_by_year.csv), [`data/neighboring_orders.csv`](data/neighboring_orders.csv), [`data/back_to_back_orders.csv`](data/back_to_back_orders.csv), [`data/near_limit_orders.csv`](data/near_limit_orders.csv), [`data/bid_limits.csv`](data/bid_limits.csv).
