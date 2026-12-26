# Overlap map: who shows up in more than one place, and what would show us more

Researched December 25, 2026. This is the fourteenth review, after [FINDINGS.md](FINDINGS.md) and the reports it links. It answers two questions: which connections appear when every record is laid side by side, and what would help us understand them better. "Not found" means not found in the posted records.

## Answer

| | Finding | Amount | How strong |
|---|---|---:|---|
| III | The second-lowest bidder on the 2025 Bloomfield Avenue job became the winner's subcontractor on that same job. It also worked under two rival firms on two other jobs | $518,876.50 contract | Strong on the facts; there is an ordinary explanation |
| JJJ | Four firms won 25 of 28 road jobs since 2016. None of the 28 award resolutions says how many firms bid or who lost | $9,524,344.50 in awards | On the record; a small local market could explain it |
| KKK | Lawyers gave most of the money that opened Tucci's 2028 campaign, three weeks after the 2024 election was over | $6,800 of $12,375 | On the record; legal |
| LLL | Tucci's campaigns reported spending far more than the gifts the public can see | $252,599.35 gap | On the record; needs the full State filings |

III is the one to look at first.

## The map

```mermaid
flowchart LR
  T["Township<br/>pays them"]
  G["Campaign<br/>gifts"]
  L["Land-use boards<br/>work for or before them"]
  D["An official lists it<br/>as income or business"]
  S["Sewer commission<br/>vendor lists"]
  B["School board<br/>pays them"]

  IN["Inglesino firms"] --- T & L & S & B
  GP["Gaccione Pomaco"] --- T & G & L & D
  AF["Artistic Fence"] --- T & G & D & B
  OS["O'Toole Scrivo"] --- T & G & S
  PZ["Piro Zinna"] --- T & S & D
  BF["Bruno & Ferraro"] --- T & G & D
  ME["McCarter & English"] --- T & G & D
  KH["Kozyra & Hartz"] --- T & L & D
  DH["Dassa-Haines"] --- T & G & L
  PE["Pennoni"] --- T & L & D
  SR["Nutley Park ShopRite"] --- T & G & B
  AC["All Clear Plumbing"] --- T & G & B
```

I counted each firm once per separate source, using seven sources. Twelve firms appear in three or more.

- **Seven of the twelve are law firms.** The others are one architect, one engineer, a grocer, a fence company and a plumber.
- **That matters because of how they're hired.** Lawyers, architects and engineers can be hired without sealed bids. So the public depends on disclosure, not price competition, to know the choice was fair.
- **Nutley is a small town.** A law firm that knows local government will turn up in several places.

The full table is `data/overlap_map_firms.csv`. The history behind most of these firms is in [CONNECTIONS.md](CONNECTIONS.md) and [DONORS_AND_CERTIFICATIONS.md](DONORS_AND_CERTIFICATIONS.md).

## III. The losing bidder that became the subcontractor

**What the records show**

1. Bids for Bloomfield Avenue were opened October 29, 2025. DLS Contracting was lowest at $518,876.50. **Cifelli & Son was second at $522,141.80,** which is $3,265.30, or 0.6%, higher. (Township bid tally, pages 1 and 2.)
2. The Board gave DLS the job on December 2, 2025, by a 5-0 vote (RES 344-25). The resolution doesn't mention the other seven bidders.
3. On May 2, 2026 the Township told residents that "DLS Contracting, and its subcontractor, Cifelli & Son Inc." would start on curbs, sidewalks and driveway aprons there.

**It has happened with two different winners**

| Job | Winner | Award | Subcontractor named by the Township |
|---|---|---:|---|
| Chestnut Street, 2022 (RES 220-22) | DLS Contracting | $614,652.50 | Cifelli & Son |
| Coeyman Avenue, 2024 (RES 206-24) | D&L Paving | $512,431.38 | Cifelli & Son |
| Bloomfield Avenue, 2025 (RES 344-25) | DLS Contracting | $518,876.50 | Cifelli & Son |

Every Township notice on file that names a subcontractor names this firm. There are four, covering these three jobs. No bid table is posted for Chestnut Street or Coeyman Avenue, so I can't tell whether Cifelli bid on those.

**Why it's worth asking.** The U.S. Justice Department lists this as a warning sign: "A successful bidder subcontracts work to competitors that submitted unsuccessful bids on the same project." The same guide says such signs "are not proof of collusion" and only "call for further investigation".

**Facts against**

- Cifelli has long done curb and sidewalk work for the Township through a Morris County purchasing group. Hiring a curb specialist for curbs is normal.
- Eight firms bid on Bloomfield Avenue. That looks like real competition, and the lowest one won.
- The work had to go to someone, and a nearby firm that had already priced it is an easy choice.
- I found no evidence of any agreement between the firms, and no campaign gifts listed under the firms' names. One $50 gift to Petracco's 2012 campaign matches the name of someone at D&L Paving. `[LEAD-UNVERIFIED]`
- State law makes bidders on public buildings name some subcontractors in advance, such as plumbers and electricians. As I read it, curb work isn't covered, so the Board may not have been told.

**A loose end.** Public Works also paid Cifelli directly: $199,093.50 on July 1, 2025 (order 25-00886). I found no vote for it. On October 21, 2025 the Board did vote on a smaller job, $67,243.50 of curbs through the Morris County group (RES 279-25), so a vote seems to be the normal step. The order number dates to about March 2025, when Cifelli was also about to start as the subcontractor on Coeyman Avenue. I have nothing showing the two overlap. The invoice would show which street it was for. No minutes are on file for the March 18, 2025 meeting. With a $345,041.00 parks order just after Storm Ida (21-02825), the firm has been paid $544,134.50 on two orders with no vote that I can find. The first may have been lawful emergency work.

## JJJ. Who wins the road work

I listed every road contract I found that was awarded after sealed bids since 2016. Yearly repaving bought through purchasing groups isn't included.

| Firm | Jobs won | Total awarded |
|---|---:|---:|
| D&L Paving | 8 | $2,928,913.55 |
| A.J.M. Contractors | 7 | $2,286,980.45 |
| Cifelli & Son | 6 | $1,638,664.10 |
| DLS Contracting | 4 | $1,708,418.30 |
| Three others, one each | 3 | $961,368.10 |

- **The losing bids are missing.** All 28 resolutions name only the winner. None says how many firms bid. Some Parks and Public Safety awards do say, such as "received two bids".
- **Only two road bid tables are on file,** from 2014 and 2025. The same five firms appear in both: the four above and Stanziale.
- **A.J.M. stopped winning.** Its seven wins all came by July 2020. It has won none of the 14 jobs since, though it bid on Bloomfield Avenue and came seventh of eight.

**Facts against.** A few local pavers splitting a town's road work is what you'd expect. In both tables the highest bid is more than 30% above the lowest, which fits real competition. Testing for turn-taking needs the losing bids.

**A shared address.** Another paving firm, Cross Roads Pavement Maintenance, printed 81 Franklin Avenue on its Township papers from 2012 to 2017. Cifelli & Son has used the same address since 2014. In 2017 Parks "received two quotes" and hired Cross Roads for $17,400 (RES 134-17). That was $100 under Nutley's limit at the time, $17,500, so no sealed bids were needed. The resolution doesn't say who gave the other quote. The two may simply share a building. `[LEAD-UNVERIFIED]`

**Credit where due.** In late 2025 the Township began posting some bid tallies. There are four on file, including Bloomfield Avenue. That is the only reason this finding was possible.

## KKK. Gifts after the election was already decided

I checked for gifts received within 60 days after each May election.

| Election | Member | Gifts after it | From lawyers | Dates |
|---|---|---:|---:|---|
| 2012 | Tucci | $6,300 | $0 | May 10 |
| 2012 | Evans | $2,500 | $0 | May 11 |
| 2016 | Tucci | $4,000 | $4,000 | May 12 |
| 2016 | Scarpelli | $3,600 | $1,075 | May 22–23 |
| 2020 | Evans | $1,000 | $0 | May 13 |
| 2024 | Tucci | $12,375 | $6,800 | June 4 to July 1 |
| 2024 | Petracco | $250 | $0 | May 20 |

- **2016:** all $4,000 came from three lawyers. Two listed the same firm, Iacullo Martino.
- **2024:** seven lawyers gave $6,800, or 55% of the money that opened Tucci's 2028 campaign. Some of their firms held Township contracts. The gifts are covered one by one in [DONORS_AND_CERTIFICATIONS.md](DONORS_AND_CERTIFICATIONS.md).

**Why it stands out.** A gift after the votes are counted can't help win that election. It goes to someone already in office.

**Facts against.** This is legal. Campaigns often raise money afterward to pay bills. The date may be when a check was deposited, not written. Lawyers aren't Tucci's main donors overall: they gave 8% of all Tucci's listed gifts, and Kelly's share is higher, at 19%.

## LLL. Campaign spending against the gifts we can see

| Tucci's campaign | Gifts reported | Spending reported | Difference |
|---|---:|---:|---:|
| 2012 | $29,204.09 | $78,289.15 | $49,085.06 |
| 2016 | $40,010.00 | $108,822.38 | $68,812.38 |
| 2020 | $36,675.00 | $86,919.37 | $50,244.37 |
| 2024 | $47,870.00 | $129,236.91 | $81,366.91 |
| 2028, so far | $12,375.00 | $15,465.63 | $3,090.63 |
| **Total** | **$166,134.09** | **$418,733.44** | **$252,599.35** |

For every dollar spent, about 40 cents matches a named donor. The gap appears in all five campaigns.

Three other members also spent more than their listed gifts in 2024: Scarpelli by $39,218.39, Petracco by $29,341.45 and Kelly by $16,616.93. Evans shows no gifts and $29,276.50 in spending. In 2020, Evans and Petracco took in more than they spent.

**The likely innocent reason.** The State's online totals match the named gifts to the cent. So they probably leave out money that is reported in other ways, such as small gifts, loans and balances carried forward. The full reports show those. I couldn't open them because the State's site doesn't allow automated reading.

**What to do.** Look up Tucci's 2024 campaign on the State election commission's site and open the final report. The lines for loans, small gifts and opening balance should explain the $81,366.91.

## Checked, and it looks normal

- **Vendors don't clearly favor the commissioner whose department pays them.** I tested 29 vendors that gave $53,090. One third went to the matching commissioner. Shuffling the gifts at random does as well more than one time in ten, so this could be chance.
- **One tilt is worth knowing.** Tucci received 50% of those vendor gifts but 29% of all listed gifts.
- **A first gift isn't followed by more Township money, as a rule.** Of 20 donor firms, payments rose for 6, fell for 4 and stayed about level for 10 over the next two years. This was a one-time test, and the script doesn't rerun it.

## How to understand the overlaps better

I ranked these by how much each would reveal for the effort.

| | Step | What it would show | Who can do it |
|---|---|---|---|
| 1 | Get the bid tables for all 28 road jobs, plus the subcontractors on each | Whether losing bidders are regularly hired by winners, or whether firms take turns | You, with Letter 8 in [ACTION_PLAN.md](ACTION_PLAN.md) |
| 2 | Open the full campaign reports by hand | What fills the $252,599.35 gap | You; start with Tucci's final 2024 report |
| 3 | Get the ownership statements that bidders must file | Whether any rival bidders share owners | You, with Letter 8 |
| 4 | Get the signed gift certifications | Whether firms reported their gifts before each contract | You, with Letter 2 |
| 5 | Get disclosure forms for 2021 to 2025 | When each official's outside job began and ended. I have 2020 and 2026, but only one form for each year between | You, from the State's site |
| 6 | Ask the Board to print every bidder and price in each award | It would make all of this visible without a records request | A question at a public meeting |

Step 6 costs the Township almost nothing. It already posted four tallies in 2025.

## Records to request

1. The full bid tally for each road job since 2016, with the date bids were opened.
2. For Chestnut Street, Coeyman Avenue and Bloomfield Avenue: the subcontractor approvals, subcontract amounts and certified payrolls.
3. The ownership statement each bidder filed for those three jobs.
4. The purchase order, invoice and street list for order 25-00886.
5. Both quotes behind RES 134-17 (June 20, 2017).

## Limits

- The map uses names. I read each match by eye, but a name match alone doesn't prove it's the same person or firm.
- I chose the firms by searching for matches. A firm I didn't think to search for could be missing.
- An official listing a firm as income doesn't show that the official worked on Township matters for it.
- Cifelli is a common name in Nutley. I didn't connect the contractor to anyone else who shares it.
- The 2025 tally is marked "unofficial".
- Legal readings are mine. A lawyer should confirm them.

## Sources outside the voting record

- [Justice Department guide: price fixing, bid rigging and market allocation](https://www.justice.gov/atr/file/810261/dl)
- [Justice Department training slides on warning signs](https://www.justice.gov/atr/page/file/1214191/dl)
- Township notices: [Chestnut Street](https://www.nutleynj.org/news/post/17026/), [Coeyman Avenue](https://www.nutleynj.org/news/post/20964/), [Bloomfield Avenue](https://www.nutleynj.org/news/post/22624/)

Tables: `data/road_contracts.csv`, `data/road_bid_tables.csv`, `data/overlap_map_firms.csv`, `data/gifts_after_elections.csv`, `data/campaign_spending_vs_gifts.csv`, `data/vendor_gifts_by_department.csv`.
