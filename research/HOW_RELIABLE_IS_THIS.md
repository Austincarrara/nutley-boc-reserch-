# How reliable is this?

Written December 25, 2026, as the twenty-fifth review, and updated in each review since. Here I tested my own reading instead of the Township's records. How much each kind of evidence counts is in [WEIGHTS_AND_DATA_FIXES.md](WEIGHTS_AND_DATA_FIXES.md). New to this folder? Start with [START_HERE.md](START_HERE.md).

## Answer

- **Copying figures and votes: reliable.** Almost every payment and every vote sheet I tested matches its page.
- **Having every payment: it wasn't, and now it nearly is.** About $12.2 million of payments were missing from the data. They are now added back, and 246 of 257 bill lists match their own printed totals.
- **Working out what they mean: less reliable.** I found at least sixty-nine mistakes in my own work, thirty-four of them already published, and corrected them. Most came from what I compared, searched for or assumed, not from misreading a number.
- **"Not found" is the weakest kind of claim here.** Many recent votes and minutes aren't posted, so it often means only that.

## What I tested

The counts are in [`data/interpretation_tests.csv`](data/interpretation_tests.csv).

| Test | Result |
|---|---|
| Is each payment's amount printed on the page the table cites? | 54,878 of 55,018 (99.7%). The scan garbled most of the other 140. This test can't see payments that were never loaded |
| Do the lines on each bill list add up to its printed total? | 223 of 257 before my fixes, 246 after |
| Do ten years of school payments match the audits? | Within $6 every year, after filling in three missing payments |
| Do 24 random vote sheets match the table, by eye? | 24 of 24 |
| Are the 38 vendor names behind [finding 9](FINDINGS.md#9-large-orders-to-vendors-never-named) still not named, if I allow for scan errors? | 38 of 38 |
| Are abstentions spoken aloud also in the votes table? | All but two small ones, plus one known mismatch ([details](ABSENCES_AND_ABSTENTIONS.md#a-second-check-december-25-2026)) |
| Do posted minutes look complete against the Township's recordings? | 126 of 127 nights. The other, May 19, 2020, lacks its evening minutes |
| Do the minutes pages read cleanly? | About 81% of pages from 2010 to 2018, and 96% since 2019, on a rough test |

The retest also found records I had missed: six more votes on bids for the [Owens Park cell tower](PARK_LAND_AND_EARLY_AWARDS.md), an October 2017 exchange about it, and the mayor's two [abstentions on the 2025 audit](ABSENCES_AND_ABSTENTIONS.md). They're now in those reports.

## Where the records run out

| Year | Nights the Board met | With minutes posted | Agenda resolutions | With a vote on file |
|---|---:|---:|---:|---:|
| 2023 | 24 | 23 | 316 | 308 |
| 2024 | 25 | 8 | 352 | 261 |
| 2025 | 26 | 21 | 363 | 319 |
| 2026 | 28 | 9 | 396 | 202 |

So for 2024 and 2026, "I found no vote" or "nobody explained it" is weak evidence by itself. The Township's recordings help: I transcribed 17 meetings, and three of them show what happened to 38 more resolutions from 2024 ([MEETINGS_WITHOUT_MINUTES.md](MEETINGS_WITHOUT_MINUTES.md)). There are no separate bill lists on file before 2016. Older ones sit inside the minutes, and I have now read 113 of them.

## What the checking script proves

`build_research.py` reads the pages again and stops if a quoted word, vote or total no longer matches.

- **It proves** that I copied most of the words and figures correctly and added them correctly.
- **It doesn't prove** that I chose the right things to compare, read a law correctly or guessed a reason correctly.
- **It can't recheck** outside websites, such as FEMA, EPA, the IRS or State permit data, or the recordings.
- **I overstated one thing.** I told you several times that the checks pass "on both database copies". The second copy has no audit PDFs beside it, so 125 checks of audit figures were skipped there. As I add checks, that count grows. They do pass on the main copy. The script now says how many it skips.

## My mistakes, and what each one taught

Each one is tagged by what went wrong in [`data/mistake_evidence.csv`](data/mistake_evidence.csv), and the evidence weights are worked out from that list. Another agent noticed that my earlier counts had stopped growing, and it was right.

| What I first said | What is right | Why it happened | What I do now |
|---|---|---|---|
| 24 large orders went to vendors never named | 56 | I picked the list by hand | Test every order by rule |
| Labor groups gave Petracco $5,600 | $38,400 | I trusted the State's label for each donor | Search by name as well as label |
| 17 meetings cite a repealed gift ordinance | 18 | A phrase was split across two lines | Join the lines before searching |
| The garbage price rose 75% | About 46% for collection | New carts were in the total | Split a price before comparing it |
| No Board record mentions the rescue squad's loss | One officer spoke of "some wrongdoings", and the State was told of fraud | I searched for one word | Search several wordings |
| State records show pay under the limit for four top jobs | Three | I looked up a former Township Attorney | Check dates in office first |
| The 2025 health insurance budget was $11,668,064 | $10,193,064 | I used the figure before employees' share | Read the line above and below |
| An old flood grant may be an unbooked loss | Probably an entry never cleared | I read one year alone | Follow an account over all years |
| Mixed hourly rates on one lawyer's bills looked odd | Probably separate contracts | I compared bills from different contracts | Match bills to contracts first |
| Five Storm Ida orders were my second-ranked lead | They are weaker: federal aid and insurance paid much of the cost, and auditors reported no problem | I hadn't looked for the income side | Check who repaid the Township |
| The cell tower timeline had six entries | It has twelve | The missing votes are titled "antenna", not "tower" | Search other names for the same thing |
| Bill lists add up from 2019 to 2025, apart from two and one with no total | One file held a second list worth $2,830,058.62, and one has no payees | I tested the lines I had, not the totals on the page | Check every list against its own total |
| Viridian Environmental was paid $283,323.12 | $350,949.65 | Its name is misspelled on several payments | Search with spaces removed and spelling variants |
| Overtime rose 71% from 2019 to 2025 | 76% | The table I used keeps one payroll on nights with two | Rebuild a series from the pages before trusting a ready-made total |
| The $1,030,000 garbage cart ordinance looked adopted | A newsletter reports it was rescinded | I trusted a file named "Adopt" | Treat a file name as a clue, not a vote |
| 10 of 24 meetings in 2024 have minutes (caught before publishing) | 9 | I counted another board's minutes | Match the board as well as the date |
| The disputed bill for the rescue squad building was a new finding | It was already finding UU | I didn't search my own list first | Check the index before adding a label |
| Eleven contracts lack the money certificate (caught before publishing) | Seven | My search missed other ways of saying it | Read every exception by eye |
| Pennoni was paid $89,196.01 less than it was (caught before publishing) | $2,111,407.73 | Scans split its name with a space | Remove spaces before matching any name |
| The squad's dissolution plan was RES 140-21 (caught before publishing) | RES 195-21 | The agenda's number didn't match the signed copy | Use the signed copy's number |
| A lawyer said the Board used the threat of condemnation (caught before publishing) | The lawyer was describing Morristown. On Franklin Avenue the Board chose not to have that power | I read one quote without the pages around it | Read the pages before and after a quote |
| The Township Attorney was Evans's lawyer in the pension case (caught before publishing) | The minutes list the attorney as present and don't say for whom | I filled a gap with a guess | Quote the page, then say what it leaves open |
| Searle Insurance's contract was approved 333 days late | It was approved before it began | The agenda printed the wrong year | Take dates from the signed copy |
| Votes on items not on the agenda are rare and normal | 26 since June 2018 weren't on even the final agenda | I compared votes with an agenda that is posted hours before the meeting | Ask whether a test could have caught the problem at all |
| 58 contracts were more than 30 days late (caught before publishing) | 53 | Same wrong-year agendas | Same |
| 777 Bloomfield Avenue's tax values were one year off (caught before publishing) | The State's file holds the 2025 list | I assumed the newest file was this year's | Match a file to a printed tax rate before dating it |
| A newsletter gave no result for November 5, 2026 (caught before publishing) | It says everything passed unanimously unless noted | I read the item, not the whole post | Read a source to the end |
| The $85,000 flood study came up in public only once after it was hired (caught before publishing) | Several times. In September 2022 Scarpelli said the final report was about a month away | I searched only for pages that named the engineer | Search for the subject, not just the name |
| Scarpelli was the first to tell residents the settlement limits what can be said (caught before publishing) | The Township Attorney, Tucci, Petracco and Kelly had said so in October 2026 | I read the last meeting first | Read every mention in date order |
| 200 Metro Boulevard paid $198,692 less than its guaranteed minimum | It probably paid what it owed. The building was finished in March 2022, and its payments fit that start | I took the start year from the Township's budget, not from when the building opened | Check when a payment starts before adding up a shortfall |
| On 11 nights since 2024 no posted record shows how anyone voted | Recordings fill in six of them | I had never opened the Township's audio files | List every kind of record before saying one isn't there |
| There was no sign of orders split to stay under the bid limit | Fifteen groups are each under Nutley's limit and together over it | I looked only for bunching near the line, and used the State's maximum | Use the town's own limit, and read neighboring order numbers |
| $5,057,810 of sewer costs left the tax bill in two years | $5,243,724 | I left out $185,914 of pay printed on the same slide | Add every line on the page |
| $13,395.75 of the chambers' rescue money matched no payment | It was two furniture orders paid with one check | I matched payments one at a time | Try adding payments made on the same day |
| 9 of 24 meetings in 2024 have minutes | 8 of 25 | One file posted as minutes holds resolutions, and I missed a meeting | Open a file before counting it |
| 53 sets of minutes are missing, and 43 were listed for approval | 55 and 45 | Two nights held two meetings, and I counted each night once | Count meetings, not dates |
| The top 20 findings stay in the top 30 at least 98% of the time | 87% for the least steady one when I checked, and lower since | I kept a sentence for two rounds without testing it again | The script now checks the counts these pages quote |
| Two clerks' pay ceilings rose 75% and 80% (caught before publishing) | Those compared different jobs that share a title | I matched on the title alone | Match the department too |
| The 2012 rule sparing long-serving staff was in a non-union pay ordinance (caught before publishing) | It was in a union one. The non-union ones that year don't mention longevity | I read the rule and not which staff it covered | Read an ordinance's title before its details |
| The public relations bill has been split five ways only since 2024 (caught before publishing) | It was split that way in 2022 too, with a year in between when Finance paid it all | I looked at recent years only | Follow an account from its first payment |
| No closed-session minutes were ever released | People who file a request get them, sometimes with parts blacked out | I searched agendas and files, not what the lawyer had told residents | Search for how officials describe a practice, not only for proof of it |
| Nutley had eight complaints at the State records council | Nine | I missed one that was settled by mediation | Check a list by town and again by year |
| A check showed no zoning file names the 18 apartments (caught before publishing) | The search was mistyped and could never have failed. Fixed, it gives the same answer | I never tried it on a page that should match | Test every search on a page I know matches |
| The terms of a rail crossing settlement were read aloud (caught before publishing) | Only the background was. The full text is in the posted resolutions | I wrote from my notes | Reread the page before writing the sentence |
| Scarpelli agreed in 2018 that the town was at its water limit (caught before publishing) | A resident said so, and Scarpelli answered "Thank you" | I read politeness as an answer | Quote the reply, and don't add a meaning to it |
| 18 votes changed a yearly project plan (caught before publishing) | 21 | I copied a count from my notes | Count from the table each time |
| The developer paid Franklin Avenue neighbors four times what the Township got, which looked like a giveaway (caught before publishing) | The assessor values that land about four times higher too | I compared prices without comparing the land | Check a second measure of value first |
| The Franklin Avenue lots held about 120 parking spaces (caught before publishing) | At least 128 | I missed a row in the photo | Count twice, on two sources |
| My request letters included every statement the law requires | They left out a signed statement about convictions, plus a phone number and a mailing address. The Clerk could have refused them | I read the law but not the form | Compare a letter with the form itself |
| The three Roche deals collected $14,185,722 through 2025 and fell $1,354,898 short | $14,054,657 and $1,485,962. A 2023 audit note counted $131,064 twice | I trusted a note without testing it against the cash page | Follow the money to its end and see if it balances |
| The Zoning Board has no say over fences | It decides residents' fence cases often | I assumed it without reading that board's own cases | Read what a board decides before saying what it doesn't |
| My 2018 State checklist score of 53 was wrong, as another agent said (caught before publishing) | It was right. The State's 2018 notice counts "prospective" answers, and a later State workbook leaves them out | I trusted a newer file over the rules of that year | Check a score against the rules in force that year, even when someone corrects me |
| The Township and the schools had no agreement in 2022 (caught before publishing) | They renewed one that November, for a school doctor. It isn't the One Nutley agreement | I searched for the committee's name only | Search for the two parties as well as the topic |
| Nobody can tell how the vote on the 800 Bloomfield Avenue tax refund went (caught before publishing) | My own transcript has five ayes | I trusted the blank vote form and forgot the recordings | Check the transcripts before calling a vote unknown |
| The fire-station design change broke the State's 20% limit on change orders (caught before publishing) | That limit doesn't cover professional services | I read the limit and not its exceptions | Read the exceptions first |
| Radio orders above the bid limit came to $226,213.93 (caught before publishing) | $194,672.03 | One order came after Nutley's limit rose to $53,000 | Compare each order with the limit on its own date |
| A law partner who chaired a State board missed its vote on Ralph Lauren's credit (caught before publishing) | That person chaired the meeting, and all 12 members present voted yes | I trusted one line of a search result | Read the whole page before saying who was there |
| Only two of 22 Essex towns had slower municipal tax growth than Nutley | As printed, yes. With two changes undone, 15 did | I compared printed lines without asking what had moved off them | Ask what left a figure before comparing it |
| Firms with a campaign-gift tie got far more exceptions than others (caught before publishing) | Most of the gap went away when I compared them with similar firms | I had compared firms that won a vote with every small supplier | Compare like with like |
| The Board chose to stop sharing State aid in 2021 (caught before publishing) | The Township's slides say sharing "was not possible" once the aid became permanent | I had read the minutes and not the slides | Read every paper from that night |
| A tie nobody mentioned shows up in 10 of 15 subject areas (caught before publishing) | Seven | I copied counts from my notes in the wrong order | Let the script print the table |
| Nutley's municipal tax was the seventh-fastest growing of 22 Essex towns, with two changes undone | Treat every town alike, and it is 9th of 18 | I adjusted Nutley and nobody else | Apply an adjustment to every town, or don't rank |
| The warehouse ban leaves one zone out (caught before publishing) | It covers every zone | I read what the Planning Board was told, not the ordinance that passed | Read the final text |
| Whoever certified the warehouse application decides if it is protected (caught before publishing) | The 2018 ruling compares what was filed with the town's list. Certifying has "no bearing" | I had read a law firm's summary | Read the ruling itself |
| The warehouse company owed the Township 23 copies and sent 18 (caught before publishing) | The Township's checklist asks for 18 | I took the Township's letter at its word | Check an official list against the form it cites |
| Homes on the Roche land contradict the Master Plan (caught before publishing) | The Planning Board changed the plan's housing chapter in 2024 | I read the 2012 plan and not the later amendment | Look for amendments before calling something a contradiction |
| "Remains valid" in the 2022 review means nothing was done (caught before publishing) | It means the review doesn't say | I read more into a sentence than it holds | Report what a paper says, and what it leaves out |
| Nutley's missing rule against hiring relatives was a new finding (caught before publishing) | An earlier round had covered it | I didn't search my own reports first | Search these reports before adding to them |
| No ordinance in Nutley can take effect sooner than 20 days after the vote | There are exceptions, including one for urgent ordinances that say so. The warehouse ban doesn't claim it, so the date holds | I quoted the rule and not its exceptions | Read the exceptions first, every time |

## What I left out, and where it is

I don't want you to think you've seen everything. These are the kinds of facts I saw and didn't write down, or only described. I left them out because they expose private people or would read as an accusation, not because they help anyone at Town Hall.

| Left out | Why | Where the public record is |
|---|---|---|
| The person charged in the rescue squad case | A charge isn't a conviction | The news report linked in [ORGANIZATIONS.md](ORGANIZATIONS.md); the Essex County court file |
| Names in medical leave, sick-day and tax-exemption votes | Private health and family facts | Resolution packets on the Township's website |
| Rank-and-file employees. Officials, board members and senior staff who sign or decide are named | They don't make the decisions | Resolution packets and State pension data |
| Home addresses, including the 8,303 in your older repo's app | Safety | Your own copy of that repo |
| Residents who spoke, bought surplus items or got refunds | They are private people | Minutes, recordings and bill lists |
| What was said on the recordings about health, families and deaths | Private, even for officials | The recordings on the Township's site |
| Donors who share only a surname with an official or contractor | A shared surname proves nothing | State campaign finance site |
| One common name that also appears on a State barred list | I couldn't tell if it was the same person. The Township paid that name $98, years after the listing ended | [State Treasury barred lists](https://www.nj.gov/treasury/revenue/debarment/) |
| Police discipline cases | The records I saw aren't about the Board | The State's yearly major-discipline reports |
| Private people named in lawsuits against companies the Township pays | They are workers or homeowners, not decision-makers | Court files, under the docket numbers in the reports |
| Anything covered by the State privacy law for police, judges and prosecutors | The law bars publishing it | I didn't look into it further |

**What I don't know, rather than left out:** which three commissioners have Township health coverage. The forms give only a number.

If you want any of these looked at, name the one you mean and I can say what the record shows and how firm it is.

## What I couldn't open

These sites block automated reading or need a sign-in. You can open them in a browser.

| Site | What it would show |
|---|---|
| State election commission (ELEC) | Full campaign reports, party committee donors and contractors' yearly gift reports |
| State disclosure site for local officials | Officials' outside jobs and property, such as Tucci's disclosures after 2020 |
| New Jersey courts | Lawsuits, the affordable housing case and the rescue squad case |
| State environment department: water system report cards, violations and the lead line map. Look up system NJ0716001 | Nutley's water loss, its signed certifications and any open violation |
| Federal securities site (SEC) | The owner's filings on 200 Metro Boulevard |
| State Labor Department | Its list of contractors barred from public jobs. Its list of employers who owe wages can be read, and I checked it |
| YouTube | Full videos of most 2026 meetings. Its rules bar programs from downloading them. [How to get the words by hand](MEETINGS_WITHOUT_MINUTES.md#meetings-i-still-cant-fill-in) |
| Several local news sites | Stories I saw only as search summaries, or not at all |

## How to use this fairly

1. Quote the record, not my description of it.
2. Give the ordinary explanation with the finding.
3. Say "not in the posted records", not "never happened".
4. When an answer arrives, add it here even if it clears the Township.
