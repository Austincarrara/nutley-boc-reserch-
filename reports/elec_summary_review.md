# Review: "Nutley Board of Commissioners - NJ ELEC Campaign Finance History (1992-2028)"

A Word document the user supplied on 2026-12-11 (stored as
`data/outside/outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx`).
It is an **outside record**: a compilation of NJ ELEC's online summary tables, not a Township document.
ELEC's website refuses automated access from here, so none of its dollar figures or filing dates could be
checked against ELEC itself. (Updated 2026-12-29: a later pull through ELEC's public search API, `report_walsh_act_elec_live.py`, reached the itemized contributions and expenditures. It confirmed the Antonelli Kantor Rivera, Dassa-Haines and O'Toole Scrivo gifts and found no refund of them. This document's summary totals and filing dates were not re-checked.) Below, "sect." is the document's section, the unit the knowledge base quotes it by
(1 overview, 2 master summary, 3 Kelly, 4 Evans, 5 Petracco, 6 Scarpelli, 7 Tucci, 8 further resources).

## What it contains

* The five current commissioners, one section each: **37 election entries** (Nutley municipal elections from
  1992 to 2028, and Essex County races) and **519 logged reports** (date received, report type, period,
  amendment number).
* For each election, ELEC's summary line, e.g. *"ELEC Summary (eid=459613) | Total Contributions: $81,785.00 |
  Total Expenses: $111,126.45"* (sect. 5, Petracco, 2024).
* It does **not** contain individual donors, committee names or cash balances. The document says so itself:
  *"Committee names and ending cash balances are not displayed on the online summary tables."* (sect. 1)

## Internal check

The master summary table (sect. 2) gives each member's totals. Recomputed from the 37 election entries, all
five agree to the cent:

| Member | Elections | Contributions ($) | Expenses ($) |
|---|---|---|---|
| Alphonse Petracco | 5 | 166,225.00 | 114,650.25 |
| Mauro G. Tucci | 9 | 166,134.09 | 418,733.44 |
| Thomas J. Evans | 8 | 109,895.00 | 74,841.55 |
| John V. Kelly, III | 5 | 88,650.61 | 58,720.56 |
| Joseph P. Scarpelli | 10 | 32,695.00 | 54,293.39 |

## Checked against the Township's records: consistent

| The document says | Township record (file, page, verbatim) |
|---|---|
| Kelly: Mayor, Public Affairs; term from May 21, 2024 | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1: "John V. Kelly, III be appointed as Mayor of the Township of Nutley"; p.6: "John V. Kelly, III be appointed as Director of Public Affairs" |
| Evans: Revenue and Finance | same file p.2: "Thomas J. Evans be appointed as Director of Revenue and Finance" |
| Tucci: Parks and Public Property | same file p.3: "Mauro G. Tucci be appointed as Director of Parks and Public Property" |
| Scarpelli: Public Works | same file p.4: "Joseph P. Scarpelli be appointed as Director of Public Works" |
| Petracco: Public Safety | same file p.5: "Alphonse Petracco be appointed as Director of Public Safety" |
| Evans and Tucci filed for the 2004 municipal election (Tucci also for 2000) | Both were already sitting before the May 2008 election: `2008-01-02_agenda_Agenda_3b70fc.pdf` p.1: "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola". On 2008-05-20 Tucci said: "been both an honor and a privilege serving with you the past 8 years" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3), i.e. since 2000. |
| Petracco and Scarpelli filed for the 2008 municipal election | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.3: "administered the oaths of office to each newly elected member of the Governing Body. Commissioner Joseph P. Scarpelli Commissioner Alphonse Petracco Commissioner Thomas J. Evans" |
| Kelly filed for the 2016 and 2020 municipal elections | He first appears as a commissioner on 2020-05-19 (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2: "JOHN V. KELLY, III, COMMISSIONER"). The Township's records therefore show him **not seated after the 2016 election** ($10,848.98 reported for it, sect. 3). |

## Not checkable from here

* Every dollar figure and filing date (ELEC blocks automated access).
* Evans's *"2003 General (Nutley Town | Municipal Office | Nonpartisan)"* entry (sect. 4). Nutley's commission
  elections are held in May, and the Township's online records begin in 2008, so they cannot show what this
  November filing was for.
* County races: Kelly 2014 (primary and general) and Scarpelli 1996-2002 (sect. 3, 6). Nothing in Township records.
* The 2028 entries for Evans and Tucci (only a D-1 for Evans so far; Tucci $12,375.00 / $15,465.63, sect. 7).
* The exclusion of two 2019 State Assembly entries filed under "TUCCI, MAURO G JR" (sect. 7), described in the
  document as a different candidate.

## What the numbers show (and do not)

* In **9 of 37** elections the reported expenses exceed the reported contributions: Kelly 2024; Evans 2024
  ($0.00 contributions, $29,276.50 expenses); Petracco 2024; Scarpelli 2024; and every Tucci campaign from
  2012 to 2028 (e.g. 2016: $40,010.00 raised, $108,822.38 spent). Without starting balances the document
  cannot show where the difference came from. Money carried over from an earlier campaign would explain it,
  but that is not shown here. It is not evidence of wrongdoing.
* Many pre-2012 entries show $0.00. The document notes that this is how ELEC's online summary displays
  paper filings, so a zero does not mean no money was raised.
* This document has no donors. The itemized contributions the user supplied next (below) do.

## The itemized contributions (second file the user supplied)

`data/outside/outside_All_Nutley_BoC_ELEC_Contributions.xlsx`: ELEC's itemized contributions to the five current
commissioners, **1,243** rows from 2009-05-19 to 2026-06-02, **$563,599.70** in all (9 rows have no date in
ELEC's export). Also an outside record. Each spreadsheet row is stored as one citable "page" (cited below as
"row"). The full analysis is section 6.8 of the knowledge report, with `campaign_vendor_matches.csv` and
`campaign_timing.csv`.

* **The two files agree.** The itemized amounts add up exactly to the summary totals for **21 of 21** elections
  that appear in both.
* **Per recipient:** Petracco $166,225.00 (560 gifts), Tucci $166,134.09 (287), Evans $109,895.00 (104),
  Kelly $88,650.61 (183), Scarpelli $32,695.00 (109).
* **Township employees:** 76 gifts ($17,820.00) came from people who gave the Township of Nutley as their
  employer. That is lawful; it is listed because the commissioners direct the departments.
* **Givers whose name matches a bill-list payee:** 48 organisation matches (the firm gave, or someone who
  listed the firm as employer gave). A *name* match only; the report names organisations, not private people.

### Timing leads (to check, not findings)

N.J.S.A. 19:44A-20.5 bars a municipality from awarding a contract worth more than $17,500, other than through a
"fair and open process", to a business entity that made a reportable contribution to a sitting official's
candidate committee "during the preceding one-year period", and bars such a contractor from making one "during
the term of that contract". 19:44A-20.8 requires the Township to get a written certification first.

1. **Antonelli Kantor Rivera** (labor counsel). ELEC lists the firm itself, type BUSINESS/CORP, as giving to
   Commissioner Petracco's 2024 campaign: $300 on 2023-10-19 (row 301) and $1,000 on 2024-04-04 (row 316).
   * RES 350-22 (2022-12-06): "Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/
     Antonelli, Kantor, Rivera (AKR) ... Effective December 1, 2022 through December 31, 2023 / Not to exceed
     $75,000.00" (`2022-12-06_agenda_BOC_Agenda_-_12-6-22_bf2263.pdf` p.4). The $300 gift falls in that term.
   * RES 305-23 (2023-12-05), 47 days after the $300 gift: the same award "Effective December 1, 2023 through
     December 31, 2024 / Not to exceed $75,000.00" (`2023-12-05_agenda_BOC_Agenda_-_12-5-23_d2c9a4.pdf` p.3).
     Petracco, Evans, Scarpelli and Tucci AYE, Kelly absent (certified vote form,
     `2023-12-05_resolution_BOC_Resolutions_-_12-5-23_556523.pdf` p.6). The $1,000 gift falls in this term.
   * RES 294-24 (2024-10-15): "Award of non-fair and open contract for labor counsel / Antonelli, Kantor and
     Rivera / Term: January 1, 2025 through December 31, 2025 / Total: not to exceed $75,000", adopted 5-0
     with Petracco AYE (`2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf` p.41).
   * Bill lists: $74,160.00 paid to the firm in 2023, $99,885.00 in 2024, $36,487.50 in 2025, $66,272.50 in 2026.
   * Open questions only ELEC or the Clerk can answer: whether each gift was "reportable" in the statute's
     sense, whether it was returned (ELEC's export shows one refund, from a different giver; updated 2026-12-29: ELEC's live data shows no refund or adjustment of either gift, `reports/walsh_act/06_round2_deep_dives.md` §1a), and what the
     firm's 19:44A-20.8 certification says.
2. **O'Toole Scrivo** (outside counsel). People who listed the firm as employer gave Commissioner Tucci $1,000
   twice on 2020-03-16 (rows 1079, 1084) and twice on 2024-06-04 (rows 971, 972). RES 296-23 (2023-11-21)
   awarded the firm a "Non-Fair and Open Professional Services Contract ... not to exceed $25,000.00 total /
   Term: November 20, 2023 through November 19, 2024" (`2023-11-21_agenda_BOC_Agenda_-_11-21-23_4b56cc.pdf` p.3);
   the 2024 gifts fall in that term. Under 19:44A-20.6 an employee's gift counts as the firm's only if the
   employee has an "interest" (more than 10%), which ELEC's data does not show.
3. **Thomas Greco Publishing** (public relations; RES 284-26 awarded it a non-fair and open contract on
   2026-10-20). The firm gave Tucci $500 on 2012-04-10 (row 1201); people who listed it as employer gave four
   $500 gifts in 2019-2020 (rows 500, 888, 1065, 1066). None falls within a year before a resolution naming the
   firm.

The report's timing table now has 32 rows (corrected 2026-12-29, second review: this paragraph said 20). 12 of them are not contract matches. Ten pair Commissioner Evans's own gifts to his committee with resolutions that appoint him or introduce his budget. One pairs a recycling coordinator's gift with his designation (RES 35-13), and one pairs a resident's gift with his tax exemption (RES 297-25). The table's new column `resolution_is_contract` marks them. The 20 contract rows are 6 for Antonelli Kantor Rivera and 8 for O'Toole Scrivo (above). Of the
other 6, five are gifts from people who listed a firm as employer (Turn Out Uniforms, Verizon, C. Walter Searle
Agency), two of them before contracts the agenda calls "fair and open" and one before a bid. The sixth is
Turn Out Uniforms itself giving Petracco $200 on 2025-10-02 (row 292), 110 days before RES 11-26 (2026-01-20),
a contract extension whose agenda description does not say how it was awarded. A gift of exactly $200 is not above the $200 reporting threshold, so on its own it would not count under 19:44A-20.5 (added 2026-12-29).

## To go further

1. **ELEC's pay-to-play filings for Antonelli Kantor Rivera and O'Toole Scrivo**, and the Clerk's copies of their
   19:44A-20.8 certifications for RES 350-22, 305-23, 294-24 and 296-23 (OPRA).
2. **ELEC pay-to-play (Form BE) data.** Business entities that receive public contracts file an annual
   statement of their contributions with ELEC (N.J.S.A. 19:44A-20.27, "Annual disclosure statement, business
   entities, contributions filed with ELEC").
3. **OPRA to the Township Clerk.** The Business Entity Disclosure Certifications, and the contribution
   disclosures that N.J.S.A. 19:44A-20.26 requires before any contract worth more than $17,500, filed with
   the resolutions that award contracts.
4. **DCA financial disclosure statements** (N.J.S.A. 40A:9-22.6, "Annual financial disclosure statement").
   Each commissioner's sources of income and business interests, from the state search (also blocked to
   automated access).
