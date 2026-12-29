# Nutley Board of Commissioners: knowledge report

Built 2026-12-29T01:51 from `data/boc.sqlite3`. Every figure is a count from the database; every row names its file and page; every quotation is verbatim. Where the record is silent the report says so. Full lists are in the CSV files beside this report.

Contents: 1 What the database holds · 2 The commissioners · 3 Mayors and directors · 4 How the Board votes · 5 Ordinances · 6 Money, contracts and interests · 7 Changes after 2026-11-05 · 8 Inconsistencies in the Township's documents · 9 Records not online (OPRA) · 10 NJ law (verbatim) · 11 Asking the agent

## 1. What the database holds

| Document type | Files | Pages | Pages read by OCR | First | Last | Re-posted copies (counted once) |
|---|---|---|---|---|---|---|
| agenda | 499 | 1453 | 14 | 2008-01-02 | 2026-12-15 | 3 |
| attachment | 7 | 174 | 15 | 2016-01-22 | 2025-07-01 | 0 |
| bill_list | 258 | 1976 | 7 | 2016-01-05 | 2026-12-01 | 0 |
| financial | 124 | 7803 | 362 |  |  | 0 |
| minutes | 457 | 29416 | 81 | 2008-01-02 | 2026-10-20 | 1 |
| news | 576 | 576 | 0 |  |  | 0 |
| ordinance | 527 | 1732 | 23 | 2016-01-05 | 2026-12-01 | 43 |
| other_board | 406 | 1293 | 385 | 2016-01-25 | 2026-12-14 | 1 |
| outside_record | 7 | 1257 | 0 |  |  | 0 |
| planning_board | 434 | 2140 | 906 | 2016-01-06 | 2026-12-16 | 1 |
| proclamation | 69 | 100 | 5 | 2016-01-19 | 2026-12-01 | 4 |
| public_notice | 408 | 577 | 52 |  |  | 0 |
| report | 371 | 2383 | 1284 | 2018-02-06 | 2026-12-01 | 2 |
| resolution | 273 | 5070 | 2352 | 2016-01-05 | 2026-11-05 | 16 |
| township_page | 17 | 17 | 0 |  |  | 0 |


Meeting dates listed by the Township (portal and archive): **518**; cancelled: **16**; held up to 2026-12-29: **501**; held with minutes online: **443**; held with no minutes online: **58** (section 9).

| Year | Listed | Cancelled | Held | Minutes online | Agenda online | Votes recorded | Audio/video link | Upcoming |
|---|---|---|---|---|---|---|---|---|
| 2008 | 26 | 0 | 26 | 19 | 25 | 19 | 0 | 0 |
| 2009 | 27 | 0 | 27 | 26 | 27 | 26 | 0 | 0 |
| 2010 | 25 | 0 | 25 | 25 | 23 | 25 | 0 | 0 |
| 2011 | 26 | 0 | 26 | 26 | 25 | 25 | 0 | 0 |
| 2012 | 30 | 0 | 30 | 30 | 29 | 30 | 0 | 0 |
| 2013 | 25 | 1 | 24 | 24 | 24 | 24 | 0 | 0 |
| 2014 | 26 | 0 | 26 | 26 | 26 | 26 | 4 | 0 |
| 2015 | 29 | 0 | 29 | 28 | 29 | 28 | 26 | 0 |
| 2016 | 28 | 0 | 28 | 26 | 28 | 26 | 26 | 0 |
| 2017 | 38 | 8 | 30 | 30 | 30 | 30 | 27 | 0 |
| 2018 | 27 | 1 | 26 | 25 | 26 | 25 | 25 | 0 |
| 2019 | 26 | 0 | 26 | 26 | 26 | 26 | 26 | 0 |
| 2020 | 25 | 0 | 25 | 24 | 24 | 25 | 25 | 0 |
| 2021 | 26 | 1 | 25 | 24 | 25 | 24 | 13 | 0 |
| 2022 | 26 | 1 | 25 | 22 | 25 | 24 | 19 | 0 |
| 2023 | 25 | 1 | 24 | 23 | 24 | 24 | 19 | 0 |
| 2024 | 26 | 1 | 25 | 9 | 24 | 22 | 15 | 0 |
| 2025 | 26 | 0 | 26 | 21 | 25 | 24 | 21 | 0 |
| 2026 | 31 | 2 | 28 | 9 | 24 | 20 | 5 | 1 |


Recorded votes (one row per member per roll call): **46,184** in **9,334** roll calls.

| How the vote was read | Rows | First | Last |
|---|---|---|---|
| certified_grid | 23321 | 2010-01-07 | 2026-10-20 |
| transcript | 17113 | 2008-06-17 | 2026-10-20 |
| minutes_summary | 5665 | 2008-01-02 | 2018-08-20 |
| legal_notice | 85 | 2013-05-16 | 2026-12-15 |


`certified_grid` = the clerk's signed Record of Vote form; `transcript` = the court reporter's verbatim roll call; `minutes_summary` = the clerk's typed minutes; `legal_notice` = the roll call printed in the Clerk's published notice of an ordinance's adoption, used only where no other record of that vote is online. When a transcript and the signed form disagree, the vote entered is the signed form's; when two copies of a form disagree, neither is entered. Both kinds of difference are listed in section 8.5.

| Unresolved item (not entered as a vote) | Source | Count |
|---|---|---|
| grid_blank | certified_grid | 877 |
| not_recorded | minutes | 145 |
| no_response | minutes | 94 |
| unrecognized_response | minutes | 83 |
| partial_exception | minutes | 39 |
| partial_abstention | minutes | 34 |
| duplicate_measure_number | certified_grid | 29 |
| speaker_mismatch | minutes | 28 |
| certification_date_conflict | certified_grid | 23 |
| grid_unreadable | certified_grid | 21 |
| source_conflict | minutes | 21 |
| grid_unassigned | certified_grid | 17 |
| superseded_by_revote | minutes | 13 |
| attendance_uncertain | minutes | 10 |
| partial_nay | minutes | 9 |
| form_peculiar | certified_grid | 8 |
| grid_incomplete | certified_grid | 8 |
| vote_corrected | minutes | 6 |
| grid_column_blank | certified_grid | 5 |
| source_conflict | legal_notice | 5 |
| duplicate_measure_number | minutes | 4 |
| summary_unattributed | minutes | 4 |
| number_conflict | minutes | 3 |
| grid_number_unconfirmed | certified_grid | 2 |
| grid_of_older_form | certified_grid | 1 |
| notice_only | legal_notice | 1 |
| partial_abstention | certified_grid | 1 |


Beside **569** marks on the signed forms the clerk also typed a note, such as "Via Phone", "Exited at 7:50 PM" or "Abstained". The note is kept with the vote (`vote_exceptions`, reason `clerk_note`).


New Jersey statutes stored: **55,955** sections, the State Constitution's included, from **68** titles (UPDATED THROUGH AMENDMENTS ADOPTED IN NOVEMBER, 2021; UPDATED THROUGH P.L.2026, c.90, and J.R.2); State rules for municipalities (N.J.A.C.): **388** sections; Local Finance Board ethics opinions: **52**. Statute citations found in Board documents: **13,041**. Audio/video links: **378** (2014-10-21 to 2026-06-16).


## 2. The commissioners, one by one

Terms and offices come from the quoted pages. Vote counts are rows in the ledger inside the member's term; `ABSENT` means recorded absent for that roll call. A member's first and last vote are the first and last roll calls in the online record, not necessarily the first and last of their service (records online start in 2008).

### Carmen A. Orechio (`ORECHIO`)

- On the Board: before the online records (2008) to 2008-05-20
  - "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1)
  - "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
  - "those who have so faithfully served this office, Commissioner Orechio and Commissioner Scarpelli" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
- Service before the online records begin, as said on the record (the earlier records themselves are not online):
  - 2008-05-20, Mayor Cocchiola: "Commissioner, former Mayor, Senator, and dean of our Board, Carmen Orechio with 40 years of service" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.2)
  - 2008-05-20, Commissioner Tucci: "Commissioner Orechio has dedicated 40 years of his life to this Township probably more than anyone, and that was 40 years of elected life" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 2,971 votes (11.08%), place 6 of 9 candidates; not on the Board afterwards
- Recorded votes: AYE **166**, NAY **0**, ABSTAIN **0**, ABSENT **33** on **9** meeting dates, 2008-01-02 to 2008-05-06.

### Joanne Cocchiola (`COCCHIOLA`)

- On the Board: before the online records (2008) to 2012-01-31
  - "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1)
  - "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
  - "Commissioner Mauro G. Tucci Commissioner Joanne Cocchiola BE IT RESOLVED" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - "Resigned Effective Noon January 31 2012" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.90)
- Service before the online records begin, as said on the record (the earlier records themselves are not online):
  - 2008-05-20, Mayor Cocchiola: "my introduction to being a member of this Board was really a wonderful experience for me when he served as Mayor and I was a Commissioner" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.2)
- Offices:
  - **Director of Public Affairs**, 2008-01-02 to 2008-05-20: "Mayor Cocchiola/Department of Public Affairs/December 2007" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1). Note: first seen in the online record on this date; the office was held earlier, before the online records begin
  - **Mayor**, 2008-01-02 to 2008-05-20: "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1). Note: first seen in the online record on this date; the office was held earlier, before the online records begin
  - **Mayor**, 2008-01-02 to 2008-05-20: "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchio…" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1). Note: first seen in the online record on this date; the office was held earlier, before the online records begin
  - **Director of Public Affairs**, 2008-05-20 to 2012-01-31: "Joanne Cocchiola be appointed as Director of Public Affairs" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.5)
  - **Mayor**, 2008-05-20 to 2012-01-31: "Joanne Cocchiola be appointed as Mayor of the Township of Nutley" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - **Mayor**, 2008-05-20 to 2012-01-31: "Resigned Effective Noon January 31 2012" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.90)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 4,734 votes (17.66%), place 1 of 9 candidates; on the Board afterwards
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2009 audit: Mayor; Director of Public Affairs (`undated_financial_2009_Audit_b42859.pdf` p.72)
  - 2010 audit: Mayor; Director of Public Affairs (`undated_financial_2010_Audit_6721c1.pdf` p.73)
  - 2011 audit: Mayor; Director of Public Affairs (to 12/30/11) (`undated_financial_2011_Audit_dae8db.pdf` p.70)
  - 2012 audit: Mayor and Director of Public Affairs (to 01131112) (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
- Recorded votes: AYE **1759**, NAY **0**, ABSTAIN **18**, ABSENT **141** on **113** meeting dates, 2008-01-02 to 2012-01-25.
- Every ABSTAIN vote (18), with the words the record has for it:
  - 2009-06-09 ORD 3104: "AN ORDINANCE PERMITTING CERTAIN ELIGIBLE EMPLOYEES TO WAIVE COVERAGE IN THE STATE HEALTH BENEFITS PLAN UNDER… [minutes_summary] (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.5) — the minutes: "Mayor Cocchiola Abstained RESOLUTIONS (15): No." (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.5)
  - 2009-06-09 RES 161-09: WHEREAS, Bids for Construction of Bloomfield Avenue Section 4 for paving of street and sidewalk and curb repl… [minutes_summary] (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.6) — the minutes: "Mayor Cocchiola Abstained No." (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.6)
  - 2010-03-16 RES 70-10: Authorize Change Order No. 2/Smith Sondy, 150 Anderson Avenue, Wallington NJ, 07057/Resurfacing of Bloomfield… [transcript] (`2010-03-16_minutes_Minutes_df5af5.pdf` p.53) — "I recuse myself due to conflict." (`2010-03-16_minutes_Minutes_df5af5.pdf` p.53)
  - 2010-06-15 RES 157-10: Renewal Plenary Retail Consumption License/547 Franklin Avenue/July 1, 2008 - June 30, 2009 [minutes_summary] (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.10) — the minutes: "Mayor Cocchiola Abstained." (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.10)
  - 2010-06-15 RES 158-10: Renewal Plenary Retail Consumption License/547 Franklin Avenue/July 1, 2009 - June 30, 2010 [minutes_summary] (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.11) — the minutes: "Mayor Cocchiola Abstained." (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.11)
  - 2010-06-15 RES 166-10: Renewal Liquor Licenses/Various/July 1, 2010- June 30, 2011 [minutes_summary] (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.12) — the minutes: "Mayor Cocchiola Abstained." (`2010-06-15_minutes_Minutes_ce8ddd.pdf` p.12)
  - 2010-07-06 RES 183-10: Amending Resolution No. 100-10/Deferred Compensation [minutes_summary] (`2010-07-06_minutes_Minutes_597f66.pdf` p.4) — the minutes: "Commissioner Evans and Mayor Cocchiola abstained due to conflict." (`2010-07-06_minutes_Minutes_597f66.pdf` p.4)
  - 2010-08-17 RES 206-10: Extend Contract/Grant Consulting Services/Millennium Strategies, LLC, 60 Roseland Avenue, Caldwell, NJ 07006/… [minutes_summary] (`2010-08-17_minutes_Minutes_3b6673.pdf` p.5) — the minutes: "Mayor Cocchiola Recused." (`2010-08-17_minutes_Minutes_3b6673.pdf` p.5)
  - 2010-12-21 RES 285-10: Award Contract/ Non-Fair & Open/Support & Maintenance Township Website/C3 Holdings, LLC/155 Franklin Avenue,… [certified_grid] (`2010-12-21_minutes_Minutes_1bcca5.pdf` p.101) — "Commissioner Evans, when we first utilized the services of I had a conflict. This is many years ago. I no longer have that conflict, but I think I'm just for safety's j ust to be sure, I'm just going to abstain from the vote" (`2010-12-21_minutes_Minutes_1bcca5.pdf` p.37)
  - 2010-12-30 RES 308-10: Award Non-Fair & Open Contract/Municipal Tax Counsel/Piro, Zinna, Cifelli, Paris & Genitempo [certified_grid] (`2010-12-30_minutes_Minutes_208d52.pdf` p.62) — "I'll abstain, due to conflict. Mr. Cifelli represents my husband, and Commissioner Evans, I'11 ask you to execute that contract?" (`2010-12-30_minutes_Minutes_208d52.pdf` p.17); earlier at the meeting: "I'm going to abstain from that, because Mr. Cifelli 4 represents my husband." (`2010-12-30_minutes_Minutes_208d52.pdf` p.4); typed on the form: "ABSTAINED DUE TO CONFLIECT" (`2010-12-30_minutes_Minutes_208d52.pdf` p.62)
  - 2011-02-15 RES 38-11: Renewal Liquor License No. 0716-33-017-007/Terrazza Restaurant/2010-2011 [certified_grid] (`2011-02-15_minutes_Minutes_d0704a.pdf` p.53) — "Abstain." (`2011-02-15_minutes_Minutes_d0704a.pdf` p.23)
  - 2011-02-15 COMMUNICATIONS: correspondence . MADAM CLERK: We also have a few items . The first one is from the Franklin Steakhouse . The… [transcript] (`2011-02-15_minutes_Minutes_d0704a.pdf` p.13) — "Abstain for conflict." (`2011-02-15_minutes_Minutes_d0704a.pdf` p.13)
  - 2011-10-18 RES 218-11: Authorize Change Order No. 1/Angelo Cifelli, Jr., Esq., 360 Passaic Avenue, Nutley, NJ 07110/$10,000.00 [certified_grid] (`2011-10-18_minutes_Minutes_0397e9.pdf` p.69) — typed on the form: "(Due to Conflict)" (`2011-10-18_minutes_Minutes_0397e9.pdf` p.69) — the records disagree: minutes_summary=AYE certified=ABSTAIN (`2011-10-18_minutes_Minutes_0397e9.pdf` p.7)
  - 2011-12-09 RES 267-11: NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners of the Township of Nutley, County of Essex, Stat… [certified_grid] (`2011-12-06_minutes_Minutes_13200c.pdf` p.125) — "Recuse ." (`2011-12-06_minutes_Minutes_13200c.pdf` p.79)
  - 2012-01-03 RES 2-12: Award Non-Fair & Open Contract/Municipal Tax Counsel/Tax Appeals/Law Firm of Piro, Zinna, Cifelli, Paris & Ge… [minutes_summary] (`2012-01-03_minutes_Minutes_e80569.pdf` p.3) — the minutes: "Commissioner Tucci & Mayor Cocchiola Abstained due to conflict." (`2012-01-03_minutes_Minutes_e80569.pdf` p.3)
  - 2012-01-17 RES 21-12: Fill Vacancy Office of the Mayor/Effective January 31, 2012 [certified_grid] (`2012-01-17_minutes_Minutes_5f3800.pdf` p.114) — "Abstain." (`2012-01-17_minutes_Minutes_5f3800.pdf` p.17)
  - 2012-01-17 COMMUNICATIONS: correspondence from the Franklin Steakhouse. The Franklin Steakhouse is seeking permission to submit an appli… [transcript] (`2012-01-17_minutes_Minutes_5f3800.pdf` p.5) — "Abstain." (`2012-01-17_minutes_Minutes_5f3800.pdf` p.5)
  - 2012-01-20 RES 24-12: NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners of the Township of Nutley that the Township Comm… [certified_grid] (`2012-01-17_minutes_Minutes_5f3800.pdf` p.78)

### Mauro G. Tucci (`TUCCI`)

- On the Board: before the online records (2008) to present (latest record)
  - "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1)
  - "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
  - "Commissioner Mauro G. Tucci Commissioner Joanne Cocchiola BE IT RESOLVED" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco" (`2012-05-15_agenda_Agenda_2d7713.pdf` p.1)
  - "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Service before the online records begin, as said on the record (the earlier records themselves are not online):
  - 2008-05-20, Commissioner Tucci: "been both an honor and a privilege serving with you the past 8 years" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
- Offices:
  - **Director of Parks and Public Property**, 2008-05-06 to 2008-05-20: "I, Commissioner Mauro G. Tucci, Director of Parks and Public Property of the Township of Nutley" (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.7). Note: first seen in the online record on this date; the office was held earlier, before the online records begin
  - **Director of Parks and Public Property**, 2008-05-20 to 2012-05-15: "Mauro G. Tucci be appointed as Director of Parks and Public Property" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - **Mayor**, 2012-01-31 to 2012-05-15: "Mauro G. Tucci be and is hereby appointed Mayor of the Township of Nutley effective January 31, 2012 and through the remainder of" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.13). Note: appointed Jan 17, 2012 to fill the vacancy left by Mayor Cocchiola's resignation
  - **Director of Parks and Public Property**, 2012-05-15 to 2016-05-17: "Mauro G. Tucci be appointed as director of parks and public property" (`2012-05-15_minutes_Minutes_02b658.pdf` p.25)
  - **Director of Parks and Public Property**, 2016-05-17 to 2020-05-19: "Mauro G. Tucci be appointed as Director of Parks and Public Property" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.3)
  - **Director of Parks and Public Property**, 2020-05-19 to 2024-05-21: "Mauro G. Tucci be appointed as Director of Parks and Public Property" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.6)
  - **Mayor**, 2020-05-19 to 2022-05-17: "Mauro G. Tucci be appointed as Mayor of the Township of Nutley, serving for two (2) years out of the four-(4) year term, from May 19, 2020 through May 17, 2022" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.1)
  - **Director of Parks and Public Property**, 2024-05-21 to present: "Mauro G. Tucci be appointed as Director of Parks and Public Property" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.3)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 3,927 votes (14.65%), place 2 of 9 candidates; on the Board afterwards
  - 2012-05-08: 3,266 votes (14.26%), place 4 of 9 candidates; on the Board afterwards
  - 2016-05-10: 3,170 votes (14.8%), place 4 of 8 candidates; on the Board afterwards
  - 2020-05-12: 4,586 votes (14.6%), place 1 of 12 candidates; on the Board afterwards [results site, not marked final (1 of 2 reporting units counted)]
  - 2024-05-14: 2,929 votes (15.77%), place 4 of 7 candidates; on the Board afterwards [results site, not marked final (20 of 21 reporting units counted)]
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2009 audit: Director of Parks and Public Property (`undated_financial_2009_Audit_b42859.pdf` p.72)
  - 2010 audit: Director of Parks and Public Property (`undated_financial_2010_Audit_6721c1.pdf` p.73)
  - 2011 audit: Director of Parks and Public Property (`undated_financial_2011_Audit_dae8db.pdf` p.70)
  - 2012 audit: Mayor (from 01131112 to 05/08/12), Director of Parks and Public Property (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
  - 2013 audit: Director of Parks and Public Property (`undated_financial_2013_Audit_daea24.pdf` p.70)
  - 2014 audit: Director of Parks and Public Property (`undated_financial_2014_Audit_63f5a5.pdf` p.70)
  - 2015 audit: Director of Parks and Public Property (`undated_financial_2015_Audit_1d28e2.pdf` p.79)
  - 2016 audit: Director of Parks and Public Property (`undated_financial_2016_Audit_7c8325.pdf` p.80)
  - 2017 audit: Director of Parks and Public Property (`undated_financial_2017_Audit_c752aa.pdf` p.81)
  - 2018 audit: Director of Parks and Public Property (`undated_financial_2018_Audit_529168.pdf` p.85)
  - 2019 audit: Director of Parks and Public Property (`undated_financial_2019_Audit_3c852e.pdf` p.88)
  - 2020 audit: Director of Parks and Public Property (`undated_financial_2020_Audit_8f0547.pdf` p.90)
  - 2021 audit: Mayor, Director of Parks and Public Property (`undated_financial_2021_Audit_5d461b.pdf` p.91)
  - 2022 audit: Mayor (to 5/16/22), Director of Parks and Public Property (`undated_financial_2022_Audit_71a61f.pdf` p.89)
  - 2023 audit: Director of Parks and Public Property (`undated_financial_2023_Audit_61eaa6.pdf` p.87)
  - 2024 audit: Director of Parks and Public Property (`undated_financial_2024_Audit_1ec713.pdf` p.87)
  - 2025 audit: Director of Parks and Public Property (`undated_financial_2025_Audit_14b4b2.pdf` p.87)
- Recorded votes: AYE **7944**, NAY **5**, ABSTAIN **47**, ABSENT **1263** on **505** meeting dates, 2008-01-02 to 2026-12-15.
- Every NAY vote:
  - 2009-01-20 UNIDENTIFIED 2009-01-20#10: a contract for furnishing and delivering one Tactical Truck be and is hereby awarded to Sirchie Acquisition Company LLC d/b/a Sirchie Finge… [transcript] (`2009-01-20_minutes_Minutes_1da5e7.pdf` p.23)
  - 2012-11-20 ORD 3223: "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMENT AND ORGANIZATION OF THE POL… [transcript] (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.12) — "Okay. I am not currently in a position to vote yes on this ordinance because I have not seen an overall plan in relation to the police department. We have had some conversations talking about different concepts. We have a chief that's retiring in the next 10…" (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.12)
  - 2017-09-19 RES 209-17: Approve Change Order / Cleary, Giacobbe, Alfieri, Jacobs, LLC / Amount of $2,044.00 [certified_grid] (`2017-09-19_resolution_Resolutions_f27a33.pdf` p.13)
  - 2019-02-19 ORD 3411: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39) — earlier at the meeting: "Because we've reintroduced --" (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39)
  - 2019-02-19 ORD 3412: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41)
- Every ABSTAIN vote (47), with the words the record has for it:
  - 2008-05-06 MINUTES: On a motion by Commissioner Scarpelli and seconded by Commissioner Orechio the Board of Commissioners Decembe… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioners Evans & Tucci - absent December 4, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)
  - 2008-05-06 MINUTES: On a motion by Commissioner Scarpelli and seconded by Commissioner Orechio the Board of Commissioners Februar… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioners Evans & Tucci - absent December 4, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)
  - 2009-06-09 RES 163-09: WHEREAS, sealed bids for furnishing and delivering POLICE UNIFORMS AND EQUIPMENT, were publicly opened and re… [minutes_summary] (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.7) — the minutes: "Commissioner Tucci Abstained No." (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.7)
  - 2009-06-09 RES 171-09: WHEREAS, the Nutley Planning Board received a $5,000.00 escrow deposit from GERARD TUCCI for property at 347-… [minutes_summary] (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.10) — the minutes: "Commissioner Tucci Abstained No." (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.10)
  - 2010-04-06 RES 100-10: Authorize Service Agreement/AXA Equitable, 500 Plaza Drive, Secaucus, NJ 07094/Deferred Compensation Plan [transcript] (`2010-04-06_minutes_Minutes_8d93c5.pdf` p.24) — "Abstain." (`2010-04-06_minutes_Minutes_8d93c5.pdf` p.24)
  - 2011-05-03 COMMUNICATIONS: Motion to approve a petition to extend liquor-licence premises for an event (Game Sports Bar and Grill, May 7… [transcript] (`2011-05-03_minutes_Minutes_26c9eb.pdf` p.6) — "I have to abstain on this one ." (`2011-05-03_minutes_Minutes_26c9eb.pdf` p.6)
  - 2012-01-03 RES 2-12: Award Non-Fair & Open Contract/Municipal Tax Counsel/Tax Appeals/Law Firm of Piro, Zinna, Cifelli, Paris & Ge… [minutes_summary] (`2012-01-03_minutes_Minutes_e80569.pdf` p.3) — the minutes: "Commissioner Tucci & Mayor Cocchiola Abstained due to conflict." (`2012-01-03_minutes_Minutes_e80569.pdf` p.3)
  - 2012-02-21 RES 57-12: Agreement/Northwest Essex Community Healthcare Network, Inc./$10,000.00 [certified_grid] (`2012-02-21_minutes_Minutes_a0efdd.pdf` p.39) — "I abstain." (`2012-02-21_minutes_Minutes_a0efdd.pdf` p.7)
  - 2012-12-18 RES 329-12: Agreement/Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville, NJ/"Mental H… [certified_grid] (`2012-12-18_minutes_Minutes_8fccfb.pdf` p.91) — "I abstain." (`2012-12-18_minutes_Minutes_8fccfb.pdf` p.27)
  - 2013-09-03 RES 215-13: Award Contract/Brush, Grass & Weed Removal/Brancato Landscaping Contractor, LLC, 105 Ohlson Avenue, Nutley, N… [certified_grid] (`2013-09-03_minutes_Minutes_61fbb8.pdf` p.69) — "I abstain." (`2013-09-03_minutes_Minutes_61fbb8.pdf` p.16)
  - 2013-12-17 RES 301-13: Authorize Agreement/Community Mental Health Services/Year 2014 [certified_grid] (`2013-12-17_minutes_Minutes_b60062.pdf` p.115) — "I abstain." (`2013-12-17_minutes_Minutes_b60062.pdf` p.28)
  - 2014-07-01 ORD 3293: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 700, ENTITLED ZONI… [transcript] (`2014-07-01_minutes_Minutes_fe221f.pdf` p.95) — "I abstain." (`2014-07-01_minutes_Minutes_fe221f.pdf` p.95)
  - 2014-07-15 RES 172-14: BE IT RESOLVED, by the Board of Comn1issioners, Township ofNutley that PashmanStein, 21 Main Street, Suite 10… [certified_grid] (`2014-07-15_minutes_Minutes_5278f4.pdf` p.165) — "I don't believe I have a conflict, but I'm going to abstain." (`2014-07-15_minutes_Minutes_5278f4.pdf` p.100)
  - 2014-08-05 ORD 3293: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 700, ENTITLED ZONI… [transcript] (`2014-08-05_minutes_Minutes_dc8469.pdf` p.93) — "I abstain." (`2014-08-05_minutes_Minutes_dc8469.pdf` p.93)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the meeting of August 19, 2014 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.48) — "Abstain." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.48)
  - 2014-12-02 RES 302-14: 2015 Agreement for Mental Health Services/Northwest Essex Community Healthcare Network, Inc., 570 Belleville… [certified_grid] (`2014-12-02_minutes_Minutes_7f27d9.pdf` p.48) — "I abstain." (`2014-12-02_minutes_Minutes_7f27d9.pdf` p.13)
  - 2015-09-15 MINUTES: minutes for August 18, 2015. I need a motion. COMMISSIONER SCARPELLI: Move. COMMISSIONER ROGERS: Second. [transcript] (`2015-09-15_minutes_Minutes_f09438.pdf` p.3) — "I abstain." (`2015-09-15_minutes_Minutes_f09438.pdf` p.3)
  - 2015-12-15 RES 370-15: Authorize Agreement with Northwest Essex Community Healthcare Network/Period of January 1, 2016 through Decem… [certified_grid] (`2015-12-15_minutes_Minutes_394e43.pdf` p.145) — "I abstain." (`2015-12-15_minutes_Minutes_394e43.pdf` p.45)
  - 2016-05-17 RES 126-16: BE IT RESOLVED, by the Board of Commissioners of the Township of Nutley, County of Essex, State of New Jersey… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.3) — "Abstain." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.27)
  - 2016-08-02 MINUTES: minutes tonight for July 12th, 2016. I need a motion, please. COMMISSIONER TUCCI: Move it. COMMISSIONER EVANS… [transcript] (`2016-08-02_minutes_Minutes_d42b3e.pdf` p.7) — "Abstain." (`2016-08-02_minutes_Minutes_d42b3e.pdf` p.7)
  - 2016-11-21 RES 279-16: 2017 Agreement with Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville/Men… [certified_grid] (`2016-11-21_resolution_Resolutions_fafba4.pdf` p.2) — "Abstain." (`2016-11-21_minutes_Minutes_775a92.pdf` p.19)
  - 2016-12-29 RES 351-16: Authorize and Approve the Appointment of Maser Consulting, P.A. / Consultant to Provide and Render Profession… [certified_grid] (`2016-12-29_resolution_Resolutions_e3b038.pdf` p.2) — "I abstain." (`2016-12-29_minutes_Minutes_e56a45.pdf` p.9)
  - 2017-07-05 RES 149-17: Amending Agreement with Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville… [certified_grid] (`2017-07-05_resolution_Resolutions_10d3c3.pdf` p.2) — "Abstain." (`2017-07-05_minutes_Minutes_01b5b5.pdf` p.36)
  - 2017-12-05 RES 271-17: 2018 Agreement with Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville/Men… [certified_grid] (`2017-12-05_resolution_Resolutions_e26660.pdf` p.15) — "I abstain." (`2017-12-05_minutes_Minutes_b40fd2.pdf` p.17)
  - 2018-12-04 RES 289-18: Authorize execution of contract with Northwest Essex Community Healthcare Network, 570 Belleville Avenue, Bel… [certified_grid] (`2018-12-04_resolution_Resolutions_9a7611.pdf` p.23) — "I abstain." (`2018-12-04_minutes_Minutes_55f3d3.pdf` p.64)
  - 2019-09-17 MINUTES: minutes. COMMISSIONER TUCCI: Second. [transcript] (`2019-09-17_minutes_Minutes_8ccbe7.pdf` p.14) — "Abstain." (`2019-09-17_minutes_Minutes_8ccbe7.pdf` p.14)
  - 2019-11-07 RES 257-19: Authorize execution of contract with Northwest Essex Community Healthcare Network, 570 Belleville Avenue, Bel… [certified_grid] (`2019-11-07_resolution_Resolutions_535108.pdf` p.1) — "Abstain." (`2019-11-07_minutes_Minutes_2c8e38.pdf` p.37)
  - 2020-08-18 MINUTES: Approve the minutes of two executive sessions, July 21 and August 11, 2020 [transcript] (`2020-08-18_minutes_Minutes_a2e698.pdf` p.5) — "I will abstain on the July 21st set of minutes, and I vote aye for the August 11th." (`2020-08-18_minutes_Minutes_a2e698.pdf` p.5)
  - 2020-12-01 RES 290-20: Authorize execution of contract with Northwest Essex Community Healthcare Network, 570 Belleville Avenue, Bel… [certified_grid] (`2020-12-01_resolution_Resolutions_7bc362.pdf` p.16) — "Aye. Oh, I'm sorry. I abstain." (`2020-12-01_minutes_Minutes_9e328d.pdf` p.23)
  - 2021-10-05 RES 265-21: RESOLUTION OF THE TOWNSHIP COMMISSIONERS OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF SETTLEMENT AG… [certified_grid] (`2021-10-05_resolution_BOC_Resolutions_-_10-5-21_6217f6.pdf` p.11) — "I abstain." (`2021-10-05_minutes_BOC_Minutes_-_10-5-21_a89fa2.pdf` p.27)
  - 2021-11-04 RES 295-21: Authorize execution of contract with Northwest Essex Community Healthcare Network, 570 Belleville Avenue, Bel… [certified_grid] (`2021-11-04_resolution_BOC_Resolutions_-_11-4-21_2c2d16.pdf` p.27) — "I abstain." (`2021-11-04_minutes_BOC_Minutes_-_11-4-21_6864d8.pdf` p.27)
  - 2022-04-05 RES 112-22: Award of professional services contract to Steven J. Martino, Esq., of the Law Firm of Iacullo, Martino, Mach… [transcript] (`2022-04-05_minutes_BOC_Minutes_-_4-5-22_0b6e0a.pdf` p.38) — "I abstain." (`2022-04-05_minutes_BOC_Minutes_-_4-5-22_0b6e0a.pdf` p.38)
  - 2022-04-19 MINUTES: minutes for March 15th, 2022 and April 5th, 2022. COMMISSIONER EVANS: Move it. COMMISSIONER PETRACCO: Second. [transcript] (`2022-04-19_minutes_BOC_Minutes_-_4-19-22_1ca15d.pdf` p.5) — "I'll abstain on the March 15th again." (`2022-04-19_minutes_BOC_Minutes_-_4-19-22_1ca15d.pdf` p.5)
  - 2022-11-14 MINUTES: minutes for sessions 1 and 2. COMMISSIONER TUCCI: Move it. COMMISSIONER PETRACCO: Second. [transcript] (`2022-11-14_minutes_BOC_Minutes_-_11-14-22_1d4760.pdf` p.7) — "Abstain." (`2022-11-14_minutes_BOC_Minutes_-_11-14-22_1d4760.pdf` p.7)
  - 2023-10-17 RES 239-23: Authorize execution of contract with Northwest Essex Community Healthcare Network / Not to exceed $20,000.00… [transcript] (`2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf` p.22) — "I abstain." (`2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf` p.22)
  - 2024-06-06 RES 144-24: Person-to-Person Transfer of Liquor License #0716-33-015-003 from Diamond Spring Café, LLC., to JAYIZZY 1081,… [certified_grid] (`2024-06-06_resolution_06.06.24_RESOLUTIONS_cae380.pdf` p.1)
  - 2024-09-03 ORD 3562: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH DIAMOND SPRING RE… [certified_grid] (`2024-09-03_ordinance_BOC_Ord_3562_Adopt_e2c59e.pdf` p.4)
  - 2024-11-21 RES 336-24: Authorize an agreement with Northwest Essex Community Healthcare Network / Provision of behavioral healthcare… [certified_grid] (`2024-11-21_resolution_BOC_Resolutions_-_11-21-24_5e7d21.pdf` p.16)
  - 2025-01-07 RES 1-25: Authorized to execute an Installment Purchase Agreement with 777 Nutley, LLC and 413 Nutley, LLC, by way of O… [certified_grid] (`2025-02-04_resolution_BOC_Resolutions_-_2-4-25_aca804.pdf` p.1) — "Abstain." (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.36)
  - 2025-01-07 HEARING ORD 3574: Hearing on: BOND ORDINANCE PROVIDING FOR THE ACQUISITION OF LANDS AND THE BUILDINGS AND STRUCTURES THEREON IN… [transcript] (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.22) — "Abstain." (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.22)
  - 2025-01-07 ORD 3574: BOND ORDINANCE PROVIDING FOR THE ACQUISITION OF LANDS AND THE BUILDINGS AND STRUCTURES THEREON IN AND BY THE… [transcript] (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.23) — "Abstain." (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.23)
  - 2025-01-07 HEARING ORD 3575: Hearing on: AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX AUTHO… [transcript] (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.24) — "Abstain." (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.24)
  - 2025-01-07 ORD 3575: AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX AUTHORIZING THE A… [transcript] (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.24) — "Abstain." (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.24)
  - 2025-01-21 RES 13-25: Resolution authorizing the issuance of not exceeding $8,000,000 Bond Anticipation Notes of the Township of Nu… [transcript] (`2025-01-21_minutes_BOC_Meeting_Minutes_-_1-21-25_9219d1.pdf` p.12) — "Abstained." (`2025-01-21_minutes_BOC_Meeting_Minutes_-_1-21-25_9219d1.pdf` p.12)
  - 2025-04-15 ORD 3580: ORDINANCE PROVIDING FOR INFORMATION TECHOLOGY COMPUTER EQUIPMENT, NETWORK AND FIBER LINE IMPROVEMENTS, IN AND… [transcript] (`2025-04-15_minutes_BOC_Minutes_-_4-15-25_0f0fae.pdf` p.13) — "Abstain." (`2025-04-15_minutes_BOC_Minutes_-_4-15-25_0f0fae.pdf` p.13)
  - 2025-12-16 RES 378-25: Changer Order No. 2 / Inglesino Taylor, LLC / OPRA-OPMA matters, compliance, procedural and general legal iss… [certified_grid] (`2025-12-16_resolution_BOC_Resolutions_-_12-16-25_81f7ef.pdf` p.50) — Deputy Mayor Evans to the member: "Excuse me, no. You have to abstain to that --" (`2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf` p.32)
  - 2025-12-16 RES 379-25: Authorize the refund of land use application fees to 777 Nutley, LLC and 789 Bloomfield C95, LLC in the amoun… [certified_grid] (`2025-12-16_resolution_BOC_Resolutions_-_12-16-25_81f7ef.pdf` p.52) — "I abstain." (`2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf` p.34)

### Thomas J. Evans (`EVANS`)

- On the Board: before the online records (2008) to present (latest record)
  - "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1)
  - "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
  - "administered the oaths of office to each newly elected member of the Governing Body. Commissioner Joseph P. Scarpelli Commissioner Alphonse Petracco Commissioner Thomas J. Evans" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
  - "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco" (`2012-05-15_agenda_Agenda_2d7713.pdf` p.1)
  - "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Offices:
  - **Director of Revenue and Finance**, 2008-05-20 to 2012-05-15: "Thomas J. Evans be appointed as Director of Revenue and Finance" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - **Director of Public Affairs**, 2012-01-31 to 2012-05-15: "there's consensus that Commissioner Evans can oversee that department" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.86). Note: oversight agreed by consensus on the record (Jan 20, 2012), not by a recorded appointing resolution
  - **Director of Revenue and Finance**, 2012-05-15 to 2016-05-17: "Thomas J. Evans be appointed as director of revenue and finance" (`2012-05-15_minutes_Minutes_02b658.pdf` p.26)
  - **Director of Revenue and Finance**, 2016-05-17 to 2020-05-19: "Thomas J. Evans be appointed as Director of Revenue and Finance" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.4)
  - **Director of Revenue and Finance**, 2020-05-19 to 2024-05-21: "Thomas J. Evans be appointed as Director of Revenue and Finance" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.3)
  - **Director of Revenue and Finance**, 2024-05-21 to present: "Thomas J. Evans be appointed as Director of Revenue and Finance" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.2)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 3,744 votes (13.97%), place 3 of 9 candidates; on the Board afterwards
  - 2012-05-08: 3,402 votes (14.85%), place 3 of 9 candidates; on the Board afterwards
  - 2016-05-10: 3,201 votes (14.94%), place 3 of 8 candidates; on the Board afterwards
  - 2020-05-12: 3,379 votes (10.76%), place 4 of 12 candidates; on the Board afterwards [results site, not marked final (1 of 2 reporting units counted)]
  - 2024-05-14: 2,615 votes (14.08%), place 5 of 7 candidates; on the Board afterwards [results site, not marked final (20 of 21 reporting units counted)]
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2009 audit: Director of Revenue and Finance (`undated_financial_2009_Audit_b42859.pdf` p.72)
  - 2010 audit: Director of Revenue and Finance (`undated_financial_2010_Audit_6721c1.pdf` p.73)
  - 2011 audit: Director of Revenue and Finance (`undated_financial_2011_Audit_dae8db.pdf` p.70)
  - 2012 audit: Director of Revenue and Finance; Acting Director of Public Affairs (from 01131112 to 05/08/12) (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
  - 2013 audit: Director of Revenue and Finance (`undated_financial_2013_Audit_daea24.pdf` p.70)
  - 2014 audit: Director of Revenue and Finance (`undated_financial_2014_Audit_63f5a5.pdf` p.70)
  - 2015 audit: Director of Revenue and Finance (`undated_financial_2015_Audit_1d28e2.pdf` p.79)
  - 2016 audit: Director of Revenue and Finance (`undated_financial_2016_Audit_7c8325.pdf` p.80)
  - 2017 audit: Director of Revenue and Finance (`undated_financial_2017_Audit_c752aa.pdf` p.81)
  - 2018 audit: Director of Revenue and Finance (`undated_financial_2018_Audit_529168.pdf` p.85)
  - 2019 audit: Director of Revenue and Finance (`undated_financial_2019_Audit_3c852e.pdf` p.88)
  - 2020 audit: Director of Revenue and Finance (`undated_financial_2020_Audit_8f0547.pdf` p.90)
  - 2021 audit: Director of Revenue and Finance (`undated_financial_2021_Audit_5d461b.pdf` p.91)
  - 2022 audit: Director of Revenue and Finance (`undated_financial_2022_Audit_71a61f.pdf` p.89)
  - 2023 audit: Director of Revenue and Finance (`undated_financial_2023_Audit_61eaa6.pdf` p.87)
  - 2024 audit: Director of Revenue and Finance (`undated_financial_2024_Audit_1ec713.pdf` p.87)
  - 2025 audit: Director of Revenue and Finance (`undated_financial_2025_Audit_14b4b2.pdf` p.87)
- Recorded votes: AYE **8337**, NAY **6**, ABSTAIN **13**, ABSENT **917** on **505** meeting dates, 2008-01-02 to 2026-12-15.
- Every NAY vote:
  - 2009-12-01 RES 302-09: Award Contract Non-Fair & Open Contract/Consulting Services/The Rodgers Group, LLC, P.O. Box 831, Island Heights, NJ 08732/Not to Exceed $3… [minutes_summary] (`2009-12-01_minutes_Minutes_d72225.pdf` p.3)
  - 2012-01-17 RES 21-12: Fill Vacancy Office of the Mayor/Effective January 31, 2012 [certified_grid] (`2012-01-17_minutes_Minutes_5f3800.pdf` p.114) — earlier at the meeting: "… We should approach the mayoral election process on this basis, free of distraction. I'm confident that Nutley will continue its long history of electing great commissioners and mayors. In May, if I am reelected, I will gladly continue to support my commissi…" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.14)
  - 2012-11-20 ORD 3223: "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMENT AND ORGANIZATION OF THE POL… [transcript] (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.10)
  - 2018-09-18 ORD 3398: ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 96, ENTITLED "LENGTH OF SERVICE AWARDS PROGRAM" [certified_grid] (`2018-09-18_ordinance_Ord_3398_Intro_db749c.pdf` p.6) — earlier at the meeting: "I have people in my department who attend training, as relevant to their jobs, and I have paid for that training as a commissioner, because it's relevant to their job, as all commissioners have done. I have made the determination to do this in a very thorough…" (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.18); earlier at the meeting: "Yeah -- I don't have it in front of me, the full timing, but it could be part -- some of it could be part of the day. Some of it could be a full day. But, yes, it's in a curricula structure. The title of the course I disagree with, because it's open. It's als…" (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.18)
  - 2019-02-19 ORD 3411: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39) — earlier at the meeting: "Procedurally --" (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39); earlier at the meeting: "It's just a procedural requirement." (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39)
  - 2019-02-19 ORD 3412: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41)
- Every ABSTAIN vote (13), with the words the record has for it:
  - 2008-02-19 MINUTES: On motion by Commissioner Scarpelli, seconded by Commissioner Orechio, the October 16, 2007 Board of Commissi… [minutes_summary] (`2008-02-19_minutes_Minutes_13fa24.pdf` p.1) — the minutes: "Commissioner Evans abstain." (`2008-02-19_minutes_Minutes_13fa24.pdf` p.1)
  - 2008-05-06 MINUTES: On a motion by Commissioner Scarpelli and seconded by Commissioner Orechio the Board of Commissioners Decembe… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioners Evans & Tucci - absent December 4, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)
  - 2008-05-06 MINUTES: On a motion by Commissioner Scarpelli and seconded by Commissioner Orechio the Board of Commissioners Februar… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioners Evans & Tucci - absent December 4, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)
  - 2009-03-03 UNIDENTIFIED 2009-03-03#24: the municipal permit fees in the amount of $ 5 71 related to the renovation of the bathroom for barrier­ free… [transcript] (`2009-03-03_minutes_Minutes_dc2e8c.pdf` p.36) — "Abstain ." (`2009-03-03_minutes_Minutes_dc2e8c.pdf` p.36)
  - 2010-04-22 RES 103-10: Waive Permit Fees/American National Red Cross [transcript] (`2010-04-22_minutes_Minutes_c4f430.pdf` p.28) — "I abstain; I'm a member of the --" (`2010-04-22_minutes_Minutes_c4f430.pdf` p.28)
  - 2010-07-06 RES 183-10: Amending Resolution No. 100-10/Deferred Compensation [minutes_summary] (`2010-07-06_minutes_Minutes_597f66.pdf` p.4) — the minutes: "Commissioner Evans and Mayor Cocchiola abstained due to conflict." (`2010-07-06_minutes_Minutes_597f66.pdf` p.4)
  - 2014-03-04 COMMUNICATIONS: communication from Enterprise Rent-A-car from Mr. Michael Copp (ph). Mr. Copp, on behalf of Enterprise Rent-A… [transcript] (`2014-03-04_minutes_Minutes_9d4061.pdf` p.5) — "I abstain. I'm a member." (`2014-03-04_minutes_Minutes_9d4061.pdf` p.5)
  - 2014-08-05 RES 178-14: Award Non-Fair & Open Contract/Hatch Mott MacDonald, 111 Wood Avenue, South Iselin, NJ 08830-4112/Professiona… [certified_grid] (`2014-08-05_minutes_Minutes_dc8469.pdf` p.205) — "I abstain with a potential conflict." (`2014-08-05_minutes_Minutes_dc8469.pdf` p.110)
  - 2015-04-21 MINUTES: minutes for March 3rd, 2015 and March 17th, 2015. I need a motion. MAYOR PETRACCO: Moved. COMMISSIONER SCARPE… [transcript] (`2015-04-21_minutes_Minutes_7cdf6f.pdf` p.5) — "I abstain from -- I approve March 3rd. I abstain from March 17th." (`2015-04-21_minutes_Minutes_7cdf6f.pdf` p.5)
  - 2016-05-17 RES 127-16: BE IT RESOLVED, by the Board of Commissioners of the Township ofNutley, County ofEssex, State ofNew Jersey th… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.4) — "Abstain." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.28)
  - 2016-11-01 MINUTES: minutes for September 20th, 2016 and October 4th, 2016. COMMISSIONER TUCCI: Move it. COMMISSIONER EVANS: Seco… [transcript] (`2016-11-01_minutes_Minutes_e30204.pdf` p.30) — "I agree. I abstain for the 4th." (`2016-11-01_minutes_Minutes_e30204.pdf` p.30)
  - 2020-11-05 ORD 3464: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 60, ENTITLED FIRST AID SQ… [transcript] (`2020-11-05_minutes_Minutes_19e40b.pdf` p.14) — "Abstain." (`2020-11-05_minutes_Minutes_19e40b.pdf` p.14)
  - 2023-11-21 ORD 3531: AN ORDINANCE TO AMEND CHAPTER 320 OF THE CODE OF THE TOWNSHIP OF NUTLEY, TO ADD ARTICLE VI, ENTITLED "MILITAR… [transcript] (`2023-11-21_minutes_BOC_Minutes_-_11-21-23_eb4e02.pdf` p.8) — "Abstain." (`2023-11-21_minutes_BOC_Minutes_-_11-21-23_eb4e02.pdf` p.8)

### Peter C. Scarpelli (`SCARPELLI`)

- On the Board: before the online records (2008) to 2008-05-20
  - "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" (`2008-01-02_agenda_Agenda_3b70fc.pdf` p.1)
  - "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
  - "those who have so faithfully served this office, Commissioner Orechio and Commissioner Scarpelli" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.1)
- Service before the online records begin, as said on the record (the earlier records themselves are not online):
  - 2008-05-20, Mayor Cocchiola: "Commissioner and former Mayor Pete Scarpelli, with almost 25 years of service" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.2)
  - 2008-05-20, Commissioner Tucci: "I thank you for your 25 years of service" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
  - 2008-05-20, Commissioner Peter C. Scarpelli: "sad about my colleague for 24 years who I sat together with for years" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
- Offices:
  - **Director of Public Works**, 2008-01-15 to 2008-05-20: "Commissioner Scarpelli/Department of Public Works/Various/August - December 2007" (`2008-01-15_agenda_Agenda_b29c0e.pdf` p.1). Note: first seen in the online record on this date; the office was held earlier, before the online records begin
- Recorded votes: AYE **175**, NAY **0**, ABSTAIN **2**, ABSENT **22** on **9** meeting dates, 2008-01-02 to 2008-05-06.
- Every ABSTAIN vote (2), with the words the record has for it:
  - 2008-05-06 MINUTES: On a motion by Commissioner Evans and seconded by Commissioner Tucci the Board of Commissioners December 31,… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioner Scarpelli - absent December 31, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)
  - 2008-05-06 MINUTES: On a motion by Commissioner Tucci and seconded by Commissioner Evans the Board of Commissioners March 4, 2008… [minutes_summary] (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4) — the minutes: "(Abstained - Commissioner Scarpelli - absent December 31, 2007)." (`2008-05-06_minutes_Minutes_8e30fb.pdf` p.4)

### Joseph P. Scarpelli (`SCARPELLI`)

- On the Board: 2008-05-20 to present (latest record)
  - "administered the oaths of office to each newly elected member of the Governing Body. Commissioner Joseph P. Scarpelli Commissioner Alphonse Petracco Commissioner Thomas J. Evans" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
  - "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco" (`2012-05-15_agenda_Agenda_2d7713.pdf` p.1)
  - "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Offices:
  - **Director of Public Works**, 2008-05-20 to 2012-05-15: "Joseph P. Scarpelli be appointed as Director of Public Works" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - **Director of Public Works**, 2012-05-15 to 2016-05-17: "Joseph P. Scarpelli be appointed as director of public works" (`2012-05-15_minutes_Minutes_02b658.pdf` p.27)
  - **Director of Public Works**, 2016-05-17 to 2020-05-19: "Joseph P. Scarpelli be appointed as Director of Public Works" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.6)
  - **Mayor**, 2016-05-17 to 2020-05-19: "Joseph P. Scarpelli be appointed as Mayor ofthe Township ofNutley" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.1)
  - **Director of Public Works**, 2020-05-19 to 2024-05-21: "Joseph P. Scarpelli be appointed as Director of Public Works" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.5)
  - **Mayor**, 2022-05-17 to 2024-05-21: "Joseph P. Scarpelli be appointed as Mayor of the Township of Nutley, serving for two (2) years out of the four-(4) year term, from May 17, 2022 through May 21, 2024" (`2022-05-17_resolution_BOC_Resolutions_-_5-17-22_a7f342.pdf` p.1)
  - **Director of Public Works**, 2024-05-21 to present: "Joseph P. Scarpelli be appointed as Director of Public Works" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.4)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 3,000 votes (11.19%), place 5 of 9 candidates; on the Board afterwards
  - 2012-05-08: 3,714 votes (16.22%), place 2 of 9 candidates; on the Board afterwards
  - 2016-05-10: 3,615 votes (16.87%), place 1 of 8 candidates; on the Board afterwards
  - 2020-05-12: 4,586 votes (14.6%), place 1 of 12 candidates; on the Board afterwards [results site, not marked final (1 of 2 reporting units counted)]
  - 2024-05-14: 2,986 votes (16.08%), place 3 of 7 candidates; on the Board afterwards [results site, not marked final (20 of 21 reporting units counted)]
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2009 audit: Director of Public Works (`undated_financial_2009_Audit_b42859.pdf` p.72)
  - 2010 audit: Director of Public Works (`undated_financial_2010_Audit_6721c1.pdf` p.73)
  - 2011 audit: Director of Public Works (`undated_financial_2011_Audit_dae8db.pdf` p.70)
  - 2012 audit: Director of Public Works (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
  - 2013 audit: Director of Public Works (`undated_financial_2013_Audit_daea24.pdf` p.70)
  - 2014 audit: Director of Public Works (`undated_financial_2014_Audit_63f5a5.pdf` p.70)
  - 2015 audit: Director of Public Works (`undated_financial_2015_Audit_1d28e2.pdf` p.79)
  - 2016 audit: Director of Public Works (`undated_financial_2016_Audit_7c8325.pdf` p.80)
  - 2017 audit: Mayor, Director of Public Works (`undated_financial_2017_Audit_c752aa.pdf` p.81)
  - 2018 audit: Mayor, Director of Public Works (`undated_financial_2018_Audit_529168.pdf` p.85)
  - 2019 audit: Mayor, Director of Public Works (`undated_financial_2019_Audit_3c852e.pdf` p.88)
  - 2020 audit: Mayor, Director of Public Works (`undated_financial_2020_Audit_8f0547.pdf` p.90)
  - 2021 audit: Director of Public Works (`undated_financial_2021_Audit_5d461b.pdf` p.91)
  - 2022 audit: Mayor (from 5/17/22), Director of Public Works (`undated_financial_2022_Audit_71a61f.pdf` p.89)
  - 2023 audit: Mayor, Director of Public Works (`undated_financial_2023_Audit_61eaa6.pdf` p.87)
  - 2024 audit: Director of Public Works (`undated_financial_2024_Audit_1ec713.pdf` p.87)
  - 2025 audit: Director of Public Works (`undated_financial_2025_Audit_14b4b2.pdf` p.87)
- Recorded votes: AYE **8891**, NAY **2**, ABSTAIN **11**, ABSENT **184** on **497** meeting dates, 2008-05-20 to 2026-12-15.
- Every NAY vote:
  - 2019-02-19 ORD 3411: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39)
  - 2019-02-19 ORD 3412: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41)
- Every ABSTAIN vote (11), with the words the record has for it:
  - 2011-10-04 ORD 3178: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED VEHI… [transcript] (`2011-10-04_minutes_Minutes_a883a2.pdf` p.39) — "I'm going to abstain as Mr. Scaperada is a relative of mine . He's an objector . But for the record, if I didn't have a conflict, I'd be voting in favor of this ." (`2011-10-04_minutes_Minutes_a883a2.pdf` p.39)
  - 2013-07-16 MINUTES: minutes this evening. They're all for the year 2013; January 4th, January 15th, February 5th, February 19th,… [transcript] (`2013-07-16_minutes_Minutes_ce3d6d.pdf` p.3) — Mayor Petracco to the member: "You need to vote abstain. Members (indiscernible) ones were just -- we'll put that on the record." (`2013-07-16_minutes_Minutes_ce3d6d.pdf` p.3)
  - 2014-10-07 MINUTES: minutes for 2005. I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 20 07. \._ I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.43) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the budget workshop of March 13, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.45) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of April 22, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 5, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 16, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.48) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2016-05-17 RES 124-16: BE IT RESOLVED, by the Board ofCommissioners ofthe Township ofNutley, County ofEssex, State ofNew Jersey that… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.1) — "Abstain." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.22)
  - 2016-05-17 RES 129-16: BE IT RESOLVED, by the Board of Commissioners of the Township of Nutley, County of Essex, State of New Jersey… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.6) — "Aye." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.29) — the records disagree: transcript=AYE certified=ABSTAIN (`2016-05-17_minutes_Minutes_22cd74.pdf` p.29)
  - 2017-07-05 RES 149-17: Amending Agreement with Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville… [certified_grid] (`2017-07-05_resolution_Resolutions_10d3c3.pdf` p.2) — "I'm also going to abstain. I don't know if I have a conflict but I'm going to be on the safe side." (`2017-07-05_minutes_Minutes_01b5b5.pdf` p.36)

### Alphonse Petracco (`PETRACCO`)

- On the Board: 2008-05-20 to present (latest record)
  - "administered the oaths of office to each newly elected member of the Governing Body. Commissioner Joseph P. Scarpelli Commissioner Alphonse Petracco Commissioner Thomas J. Evans" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.3)
  - "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco" (`2012-05-15_agenda_Agenda_2d7713.pdf` p.1)
  - "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Offices:
  - **Director of Public Safety**, 2008-05-20 to 2012-05-15: "Alphonse Petracco be appointed as Director of Public Safety" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.4)
  - **Director of Public Safety**, 2012-05-15 to 2016-05-17: "Alphonse Petracco be appointed director of public safety" (`2012-05-15_minutes_Minutes_02b658.pdf` p.28)
  - **Mayor**, 2012-05-15 to 2016-05-17: "Alphonse Petracco be appointed as mayor of the township of Nutley" (`2012-05-15_minutes_Minutes_02b658.pdf` p.21)
  - **Director of Public Safety**, 2016-05-17 to 2020-05-19: "Alphonse Petracco be appointed as Director of Public Safety" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.5)
  - **Director of Public Safety**, 2020-05-19 to 2024-05-21: "Alphonse Petracco be appointed as Director of Public Safety" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.4)
  - **Director of Public Safety**, 2024-05-21 to present: "Alphonse Petracco be appointed as Director of Public Safety" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.5)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2008-05-13: 3,471 votes (12.95%), place 4 of 9 candidates; on the Board afterwards
  - 2012-05-08: 3,727 votes (16.27%), place 1 of 9 candidates; on the Board afterwards
  - 2016-05-10: 3,265 votes (15.24%), place 2 of 8 candidates; on the Board afterwards
  - 2020-05-12: 4,549 votes (14.49%), place 3 of 12 candidates; on the Board afterwards [results site, not marked final (1 of 2 reporting units counted)]
  - 2024-05-14: 3,062 votes (16.49%), place 2 of 7 candidates; on the Board afterwards [results site, not marked final (20 of 21 reporting units counted)]
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2009 audit: Director of Public Safety (`undated_financial_2009_Audit_b42859.pdf` p.72)
  - 2010 audit: Director of Public Safety (`undated_financial_2010_Audit_6721c1.pdf` p.73)
  - 2011 audit: Director of Public Safety (`undated_financial_2011_Audit_dae8db.pdf` p.70)
  - 2012 audit: Mayor (from 05/08112), Director of Public Safety (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
  - 2013 audit: Mayor, Director of Public Safety (`undated_financial_2013_Audit_daea24.pdf` p.70)
  - 2014 audit: Mayor, Director of Public Safety (`undated_financial_2014_Audit_63f5a5.pdf` p.70)
  - 2015 audit: Mayor, Director of Public Safety (`undated_financial_2015_Audit_1d28e2.pdf` p.79)
  - 2016 audit: Mayor, Director of Public Safety (`undated_financial_2016_Audit_7c8325.pdf` p.80)
  - 2017 audit: Director of Public Safety (`undated_financial_2017_Audit_c752aa.pdf` p.81)
  - 2018 audit: Director of Public Safety (`undated_financial_2018_Audit_529168.pdf` p.85)
  - 2019 audit: Director of Public Safety (`undated_financial_2019_Audit_3c852e.pdf` p.88)
  - 2020 audit: Director of Public Safety (`undated_financial_2020_Audit_8f0547.pdf` p.90)
  - 2021 audit: Director of Public Safety (`undated_financial_2021_Audit_5d461b.pdf` p.91)
  - 2022 audit: Director of Public Safety (`undated_financial_2022_Audit_71a61f.pdf` p.89)
  - 2023 audit: Director of Public Safety (`undated_financial_2023_Audit_61eaa6.pdf` p.87)
  - 2024 audit: Director of Public Safety (`undated_financial_2024_Audit_1ec713.pdf` p.87)
  - 2025 audit: Director of Public Safety (`undated_financial_2025_Audit_14b4b2.pdf` p.87)
- Recorded votes: AYE **7932**, NAY **3**, ABSTAIN **30**, ABSENT **1074** on **497** meeting dates, 2008-05-20 to 2026-12-15.
- Every NAY vote:
  - 2013-03-19 ORD 3229: AN ORDINANCE TO AMEND AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE… [transcript] (`2013-03-19_minutes_Minutes_6981a6.pdf` p.69)
  - 2019-02-19 ORD 3411: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39)
  - 2019-02-19 ORD 3412: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41)
- Every ABSTAIN vote (30), with the words the record has for it:
  - 2010-05-18 RES 127-10: Amendment to Resolution No. 94-10/C. Walter Searle Insurance/Correct Contract Amount $32,152.28 [minutes_summary] (`2010-05-18_minutes_Minutes_7fa7da.pdf` p.7) — the minutes: "Commissioner Petracco Abstained, Commissioner Evans Absent/Excused." (`2010-05-18_minutes_Minutes_7fa7da.pdf` p.7)
  - 2011-01-04 ORD 3156: AN ORDINANCE TO AMEND AN ORDINANCE ENTITLED OUTDOOR CAFES AND SIDWALK CAFES SPECIFICALLY, Section V 700- 41 (… [transcript] (`2011-01-04_minutes_Minutes_b951ed.pdf` p.27) — "Abstain (indiscernible)." (`2011-01-04_minutes_Minutes_b951ed.pdf` p.27)
  - 2012-07-03 RES 173-12: Appointment/Township Physician/Dr. Maryann Alessio/Effective August 3, 2012 [certified_grid] (`2012-07-03_minutes_Minutes_ce1a23.pdf` p.68) — "I abstain." (`2012-07-03_minutes_Minutes_ce1a23.pdf` p.10)
  - 2012-09-04 HEARING ORD 3217: Hearing on: AN ORDINANCE TO AMEND AN ORDINANCE ENTITLED "AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS… [transcript] (`2012-09-04_minutes_Minutes_6f7b80.pdf` p.18) — "I abstain." (`2012-09-04_minutes_Minutes_6f7b80.pdf` p.18)
  - 2012-09-04 ORD 3217: AN ORDINANCE TO AMEND AN ORDINANCE ENTITLED "AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYE… [transcript] (`2012-09-04_minutes_Minutes_6f7b80.pdf` p.19) — "Again, I about taken and I only abstain because will children (indiscernible) her." (`2012-09-04_minutes_Minutes_6f7b80.pdf` p.19)
  - 2012-12-04 RES 314-12: Authorize Various Escrow Refunds/$4,975.00 [certified_grid] (`2012-12-04_minutes_Minutes_38a8b3.pdf` p.58) — "Aye." (`2012-12-04_minutes_Minutes_38a8b3.pdf` p.20) — the records disagree: transcript=AYE certified=ABSTAIN (`2012-12-04_minutes_Minutes_38a8b3.pdf` p.20)
  - 2013-03-19 BILLS: bills. COMMISSIONER TUCCI: Second. [transcript] (`2013-03-19_minutes_Minutes_6981a6.pdf` p.54) — "I abstain." (`2013-03-19_minutes_Minutes_6981a6.pdf` p.54)
  - 2013-05-07 RES 119-13: Award Contract/"Insurance Accident & Safety Review Board Meetings"/C. Walter Searle Agency, 410 Franklin Aven… [certified_grid] (`2013-05-07_minutes_Minutes_1a1d7f.pdf` p.52) — "I abstain." (`2013-05-07_minutes_Minutes_1a1d7f.pdf` p.15)
  - 2013-06-04 RES 140-13: Null & Void Liquor License Transfer Application/# 0716-32-020-009 [certified_grid] (`2013-06-04_minutes_Minutes_12af9b.pdf` p.81) — "I abstain." (`2013-06-04_minutes_Minutes_12af9b.pdf` p.16)
  - 2013-06-18 RES 159-13: Authorize Person to Person Liquor License Transfer/ FROM: Kishan Restaurant, Inc. T/A Franklin Steakhouse TO:… [certified_grid] (`2013-06-18_minutes_Minutes_edd961.pdf` p.103) — "I abstain." (`2013-06-18_minutes_Minutes_edd961.pdf` p.31)
  - 2013-07-02 RES 171-13: Renewal/Liquor License No. 0716-32-020-009/Carrino DiMaggio (Pocket License)/July 1, 2013 - June 30, 2013 [certified_grid] (`2013-07-02_minutes_Minutes_118e3b.pdf` p.79) — "I abstain." (`2013-07-02_minutes_Minutes_118e3b.pdf` p.22)
  - 2014-02-04 RES 31-14: Award Professional Services Contract/Consultant & Risk Manager/C. Walter Searle Insurance, 410 Franklin Avenu… [certified_grid] (`2014-02-04_minutes_Minutes_a0a319.pdf` p.72) — "I abstain." (`2014-02-04_minutes_Minutes_a0a319.pdf` p.11)
  - 2014-03-04 RES 57A-14: Authorize Zoning Escrow Refund/Professional Services/M. Russ, 111 Centre Street [certified_grid] (`2014-03-04_minutes_Minutes_9d4061.pdf` p.227) — "I abstain." (`2014-03-04_minutes_Minutes_9d4061.pdf` p.20)
  - 2014-05-20 RES 119-14: Merchant Services/LINK2GOV CORP/FIS, 601 Riverside Avenue, Jacksonville, Florida 32204 [certified_grid] (`2014-05-20_minutes_Minutes_932f91.pdf` p.121) — "I'm going to abstain because I use this at my two businesses that I have. I do business with them so I" (`2014-05-20_minutes_Minutes_932f91.pdf` p.30)
  - 2014-07-15 RES 164-14: Authorize Renewal of 2 Liquor Licenses/2014-2015 Licensing Period/"Nutley Pub Associates, LLC & "Carrino Dima… [certified_grid] (`2014-07-15_minutes_Minutes_5278f4.pdf` p.169) — "I'm going to abstain." (`2014-07-15_minutes_Minutes_5278f4.pdf` p.106)
  - 2014-10-07 MINUTES: minutes for 2005. I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 20 07. \._ I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.43) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 2008? I need a motion. UNIDENTIFIED SPEAKER: Motion. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.44) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the budget workshop of March 13, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.46) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of April 22, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 5, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 16, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.48) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2015-03-03 RES 66-15: Award Contract for Insurance Accident and Safety Review/C. Walter Searle Insurance Agency LLC, 410 Franklin A… [certified_grid] (`2015-03-03_minutes_Minutes_678cc1.pdf` p.36) — "I abstain. I do some business with Searle Insurance." (`2015-03-03_minutes_Minutes_678cc1.pdf` p.8)
  - 2015-03-03 RES 67-15: Award Contract for Consultant and Risk Manager/ C. Walter Searle Insurance Agency LLC, 410 Franklin Avenue, N… [certified_grid] (`2015-03-03_minutes_Minutes_678cc1.pdf` p.37) — "I abstain." (`2015-03-03_minutes_Minutes_678cc1.pdf` p.10)
  - 2015-04-07 COMMUNICATIONS: Motion to approve a social affair permit for the committee to re-elect Mayor Petracco (May 8, 2015) [transcript] (`2015-04-07_minutes_Minutes_72be28.pdf` p.20) — "I guess I have to abstain on that one." (`2015-04-07_minutes_Minutes_72be28.pdf` p.20)
  - 2015-09-15 MINUTES: minutes for August 18, 2015. I need a motion. COMMISSIONER SCARPELLI: Move. COMMISSIONER ROGERS: Second. [transcript] (`2015-09-15_minutes_Minutes_f09438.pdf` p.3) — "I was absent so I'll abstain also." (`2015-09-15_minutes_Minutes_f09438.pdf` p.3)
  - 2015-11-23 RES 335-15: Authorize One-Year Extension for Contract for Insurance Accident and Safety Review Board Meetings/C. Walter S… [certified_grid] (`2015-11-23_minutes_Minutes_4ac7be.pdf` p.128) — "I will abstain. I do some business with Searle." (`2015-11-23_minutes_Minutes_4ac7be.pdf` p.77)
  - 2015-12-15 COMMUNICATIONS: communications (indiscernible). MAYOR PETRACCO: Oh, I'm sorry. Yeah, I see a (indiscernible). MADAM CLERK: Ok… [transcript] (`2015-12-15_minutes_Minutes_394e43.pdf` p.4) — "I guess I'll abstain on that, obviously." (`2015-12-15_minutes_Minutes_394e43.pdf` p.4)
  - 2016-05-17 RES 128-16: BE IT RESOLVED, by the Board of Commissioners of the Township ofNutley, County of Essex, State of New Jersey… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.5) — typed on the form: "ABSTAIN" (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.5)
  - 2017-12-05 RES 267-17: OneYear Extension / C. Walter Searle Contract / Accident Safety Review and Consulting [certified_grid] (`2017-12-05_resolution_Resolutions_e26660.pdf` p.9) — "I have to abstain, only because I do business with Bobby Searle." (`2017-12-05_minutes_Minutes_b40fd2.pdf` p.20)

### Steven L. Rogers (`ROGERS`)

- On the Board: 2012-05-15 to 2020-05-19
  - "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco" (`2012-05-15_agenda_Agenda_2d7713.pdf` p.1)
  - "ROLL CALL: Commissioner Steven L. Rogers Commissioner Mauro G. Tucci Commissioner Thomas J. Evans Commissioner Alphonse Petracco Mayor Joseph P. Scarpelli" (`2020-05-05_agenda_Agenda_98c95d.pdf` p.1)
  - "To outgoing Commissioner Rogers" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.45)
- Offices:
  - **Director of Public Affairs**, 2012-05-15 to 2016-05-17: "Steven Rogers be appointed as Director of Public Affairs" (`2012-05-15_minutes_Minutes_02b658.pdf` p.79)
  - **Director of Public Affairs**, 2016-05-17 to 2020-05-19: "Steven L. Rogers be appointed as Director of Public Affairs" (`2016-05-17_resolution_Resolutions_b9493b.pdf` p.2)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2012-05-08: 2,078 votes (9.07%), place 5 of 9 candidates; on the Board afterwards
  - 2016-05-10: 3,080 votes (14.38%), place 5 of 8 candidates; on the Board afterwards
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2012 audit: Director of Public Affairs (from 05/08/12) (`undated_financial_2012_Audit_c5f3f8.pdf` p.69)
  - 2013 audit: Director of Public Affairs (`undated_financial_2013_Audit_daea24.pdf` p.70)
  - 2014 audit: Director of Public Affairs (`undated_financial_2014_Audit_63f5a5.pdf` p.70)
  - 2015 audit: Director of Public Affairs (`undated_financial_2015_Audit_1d28e2.pdf` p.79)
  - 2016 audit: Director of Public Affairs (`undated_financial_2016_Audit_7c8325.pdf` p.80)
  - 2017 audit: Director of Public Affairs (`undated_financial_2017_Audit_c752aa.pdf` p.81)
  - 2018 audit: Director of Public Affairs (`undated_financial_2018_Audit_529168.pdf` p.85)
  - 2019 audit: Director of Public Affairs (`undated_financial_2019_Audit_3c852e.pdf` p.88)
  - 2020 audit: Director of Public Affairs (`undated_financial_2020_Audit_8f0547.pdf` p.90)
- Recorded votes: AYE **3477**, NAY **4**, ABSTAIN **32**, ABSENT **662** on **229** meeting dates, 2012-05-15 to 2020-05-05.
- Every NAY vote:
  - 2012-11-20 ORD 3223: "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMENT AND ORGANIZATION OF THE POL… [transcript] (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.9) — earlier at the meeting: "… I don't know. I don't know if this will save taxpayer dollars. I haven't seen it. I'll leave that the money and the financial end of it to the experts on this Board. I am an expert in law enforcement so I feel I'm qualified to make some judgments and if I'm…" (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.7)
  - 2013-02-05 RES 46-13: Award Professional Services Contract/"Analysis of the Nutley Police Department/SDM Protective Consulting, LLC, 5 Fieldstone Court, East Han… [certified_grid] (`2013-02-05_minutes_Minutes_218f32.pdf` p.77) — the records disagree: transcript=AYE certified=NAY (`2013-02-05_minutes_Minutes_218f32.pdf` p.22)
  - 2019-02-19 ORD 3411: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.38)
  - 2019-02-19 ORD 3412: ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING… [transcript] (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41) — "Procedures." (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41)
- Every ABSTAIN vote (32), with the words the record has for it:
  - 2012-06-19 MINUTES: Commissioner Scarpelli made a motion to approve the March 6, 2012, March 20, 2012, March 29, 2012 (Budget Wor… [minutes_summary] (`2012-06-19_minutes_Minutes_72f77a.pdf` p.2) — the minutes: "Mayor ; Petracco Absent/Excused, Commissioner Rogers abstained." (`2012-06-19_minutes_Minutes_72f77a.pdf` p.2)
  - 2012-09-18 MINUTES: minutes this evening, Mayor. MAYOR PETRACCO: Thank you. Move it. UNIDENTIFIED MALE SPEAKER: Second. [transcript] (`2012-09-18_minutes_Minutes_25af1c.pdf` p.3) — "I abstain on the 17th of April, the 1st of May -- I wasn't here." (`2012-09-18_minutes_Minutes_25af1c.pdf` p.3)
  - 2013-10-01 RES 239-13: Nutley PBA Local# 33/Memorandum of Understanding/4 Year Contract [certified_grid] (`2013-10-01_minutes_Minutes_771bcb.pdf` p.65) — "As mandated by State statute, I'll have to abstain to avoid a conflict of interest." (`2013-10-01_minutes_Minutes_771bcb.pdf` p.29)
  - 2014-02-04 MINUTES: minutes this evening. I'll read the dates into the record. September 17th, 2013; October 1st, 2013; October 1… [transcript] (`2014-02-04_minutes_Minutes_a0a319.pdf` p.5)
  - 2014-09-02 ORD 3298: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMEN… [transcript] (`2014-09-02_minutes_Minutes_b9d318.pdf` p.10) — "I abstain on the advice of counsel." (`2014-09-02_minutes_Minutes_b9d318.pdf` p.10)
  - 2014-10-07 MINUTES: minutes for 2005. I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.40) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 20 07. \._ I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.43) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 2008? I need a motion. UNIDENTIFIED SPEAKER: Motion. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.43) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 2009? I need a motion. UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.44) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: minutes for 2010? UNIDENTIFIED SPEAKER: Move it. UNIDENTIFIED SPEAKER: Second. [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.45) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the budget workshop of March 13, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.45) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the budget workshop of March 12, 2009 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.46) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of April 22, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.46) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 5, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 MINUTES: Motion to approve the minutes of the special meeting with the Board of Education of May 16, 2008 [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.47) — Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just…" (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41)
  - 2014-10-07 HEARING ORD 3298: Hearing on: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED… [transcript] (`2014-10-07_minutes_Minutes_3abe51.pdf` p.69) — "Abstain." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.69)
  - 2015-02-17 MINUTES: minutes for January 20th, 2015. I need a motion. COMMISSIONER TUCCI: Move it. COMMISSIONER EVANS: Second. [transcript] (`2015-02-17_minutes_Minutes_dbae0c.pdf` p.17) — "Abstain." (`2015-02-17_minutes_Minutes_dbae0c.pdf` p.17)
  - 2016-05-17 RES 125-16: BE IT RESOLVED, by the Board of Commissioners of the Township ofNutley, County ofEssex, State ofNew Jersey th… [certified_grid] (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.2) — "Abstain." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.26)
  - 2016-10-18 RES 255-16: Support North Jersey Casino Referendum on November 8, 2016 [transcript] (`2016-10-18_minutes_Minutes_adff7c.pdf` p.45) — "I abstain." (`2016-10-18_minutes_Minutes_adff7c.pdf` p.45)
  - 2016-11-01 MINUTES: minutes -- for September 6th, 2016; September 20th, 2016, first session; September 20th, 2016, the second ses… [transcript] (`2016-11-01_minutes_Minutes_e30204.pdf` p.29) — Madam Clerk to the member: "You just need to abstain." (`2016-11-01_minutes_Minutes_e30204.pdf` p.29)
  - 2016-11-01 MINUTES: minutes for September 20th, 2016 and October 4th, 2016. COMMISSIONER TUCCI: Move it. COMMISSIONER EVANS: Seco… [transcript] (`2016-11-01_minutes_Minutes_e30204.pdf` p.30) — Madam Clerk to the member: "You just need to abstain." (`2016-11-01_minutes_Minutes_e30204.pdf` p.29)
  - 2017-03-13 RES 69-17: WHEREAS, the PBA Local 33 and PBA Local 33 (Superiors) ( collectively referred to as "PBA") filed an Unfair P… [certified_grid] (`2017-03-07_resolution_Resolutions_5c06ba.pdf` p.2) — "… It's changing because men and women like you have maintained your integrity, still enforce the law. You still went out and you did your job. Especially in Nutley, we're very proud to say we still have the finest police department if not in the state, in the…" (`2017-03-07_minutes_Minutes_6a3fa8.pdf` p.9)
  - 2017-10-03 ORD 3364: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.40) — "Counsel has completed some extensive research on to whether I can vote on the contract or not. His decision has been that I will have to recuse myself due to a conflict of interest and he gives this advance to protect us all, both the Township and the integri…" (`2017-10-03_minutes_Minutes_634040.pdf` p.40)
  - 2017-10-03 HEARING ORD 3365: Hearing on: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COU… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.46) — "Abstain on advice on counsel." (`2017-10-03_minutes_Minutes_634040.pdf` p.46)
  - 2017-10-03 HEARING ORD 3366: Hearing on: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COU… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.48) — "Abstain." (`2017-10-03_minutes_Minutes_634040.pdf` p.48)
  - 2017-10-03 ORD 3366: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.48) — "Abstain." (`2017-10-03_minutes_Minutes_634040.pdf` p.48)
  - 2017-10-03 HEARING ORD 3367: Hearing on: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COU… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.49) — "Abstain ." (`2017-10-03_minutes_Minutes_634040.pdf` p.49)
  - 2017-10-03 ORD 3367: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX… [transcript] (`2017-10-03_minutes_Minutes_634040.pdf` p.49) — "Abstain ." (`2017-10-03_minutes_Minutes_634040.pdf` p.49)
  - 2018-03-20 ORD 3380: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 532, ENTITLED "REN… [certified_grid] (`2018-03-20_ordinance_Ord_3380_Adopt_ec959c.pdf` p.9) — "I abstain." (`2018-03-20_minutes_Minutes_7f7a68.pdf` p.41)
  - 2018-03-20 HEARING ORD 3380: Hearing on: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 532, E… [transcript] (`2018-03-20_minutes_Minutes_7f7a68.pdf` p.40) — "I abstain." (`2018-03-20_minutes_Minutes_7f7a68.pdf` p.40)
  - 2019-07-16 RES 188-19: Authorize the renewal of a Liquor License issued to Huddle Sports Bar and Grill, LLC T/A The Huddle Sports Ba… [certified_grid] (`2019-07-16_resolution_Resolutions_a56e4f.pdf` p.5) — "Abstain." (`2019-07-16_minutes_Minutes_bbb015.pdf` p.30)
  - 2020-03-17 MINUTES: minutes for February 18th, 2020. We need a motion. COMMISSIONER PETRACCO: Move it. COMMISSIONER TUCCI: Second. [transcript] (`2020-03-17_minutes_Minutes_889581.pdf` p.5) — "Will I abstain on that one? Was that the meeting that I missed, I believe?" (`2020-03-17_minutes_Minutes_889581.pdf` p.5)

### John V. Kelly, III (`KELLY`)

- On the Board: 2020-05-19 to present (latest record)
  - "JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER" (`2020-05-19_minutes_Minutes_a83fed.pdf` p.2)
  - "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Offices:
  - **Director of Public Affairs**, 2020-05-19 to 2024-05-21: "John V. Kelly, III be appointed as Director of Public Affairs" (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.2)
  - **Director of Public Affairs**, 2024-05-21 to present: "John V. Kelly, III be appointed as Director of Public Affairs" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.6)
  - **Mayor**, 2024-05-21 to present: "John V. Kelly, III be appointed as Mayor of the Township of Nutley" (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1)
- Commissioner elections (Essex County Clerk results, an outside record; on the Board afterwards per the Board's own records):
  - 2016-05-10: 2,487 votes (11.61%), place 6 of 8 candidates; not on the Board afterwards
  - 2020-05-12: 2,922 votes (9.31%), place 5 of 12 candidates; on the Board afterwards [results site, not marked final (1 of 2 reporting units counted)]
  - 2024-05-14: 3,223 votes (17.35%), place 1 of 7 candidates; on the Board afterwards [results site, not marked final (20 of 21 reporting units counted)]
- As the Township's annual audits list them (schedule "Officials in Office and Surety Bonds", verbatim):
  - 2021 audit: Director of Public Affairs (`undated_financial_2021_Audit_5d461b.pdf` p.91)
  - 2022 audit: Director of Public Affairs (`undated_financial_2022_Audit_71a61f.pdf` p.89)
  - 2023 audit: Director of Public Affairs (`undated_financial_2023_Audit_61eaa6.pdf` p.87)
  - 2024 audit: Mayor, Director of Public Affairs (`undated_financial_2024_Audit_1ec713.pdf` p.87)
  - 2025 audit: Mayor, Director of Public Affairs (`undated_financial_2025_Audit_14b4b2.pdf` p.87)
- Recorded votes: AYE **2790**, NAY **1**, ABSTAIN **23**, ABSENT **220** on **154** meeting dates, 2020-05-19 to 2026-12-15.
- Every NAY vote:
  - 2026-09-15 RES 254-26: Municipal and State support for timely regulation of Artificial Intelligence Technology to protect public health, safety, and welfare [certified_grid] (`2026-09-15_resolution_BOC_Resolutions_-_9-15-26_db4d6b.pdf` p.25)
- Every ABSTAIN vote (23), with the words the record has for it:
  - 2020-05-19 RES 113-20: Authorize the Municipal Clerk to advertise for sealed bids for Witherspoon Street Roadway Improvement Project… [certified_grid] (`2020-05-19_resolution_Resolutions_232234.pdf` p.5) — typed on the form: "Abstain" (`2020-05-19_resolution_Resolutions_232234.pdf` p.5)
  - 2020-05-19 RES 115-20: Memorialize the approval for Cablevision of Oakland, 40 Potash Road, Oakland, New Jersey to install a ROLT an… [certified_grid] (`2020-05-19_resolution_Resolutions_232234.pdf` p.9) — typed on the form: "Abstain" (`2020-05-19_resolution_Resolutions_232234.pdf` p.9)
  - 2020-05-19 RES 116-20: Award a contract for Roofing Service and Purchase to Gabriele Roofing and Siding, Inc. / Total: $90,000.00 [certified_grid] (`2020-05-19_resolution_Resolutions_232234.pdf` p.13) — typed on the form: "Abstain" (`2020-05-19_resolution_Resolutions_232234.pdf` p.13)
  - 2020-06-04 MINUTES: minutes for April 21st, 2020. I need a motion, please. COMMISSIONER EVANS: Move it. THE CLERK: I need a secon… [transcript] (`2020-06-04_minutes_Minutes_faf86a.pdf` p.8) — "Abstain." (`2020-06-04_minutes_Minutes_faf86a.pdf` p.8)
  - 2020-06-04 HEARING ORD 3443: Hearing on: ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO ESTABLISH A CAP BANK (N.J.S.… [transcript] (`2020-06-04_minutes_Minutes_faf86a.pdf` p.26) — "Abstain." (`2020-06-04_minutes_Minutes_faf86a.pdf` p.26)
  - 2020-06-04 HEARING ORD 3443: Hearing on: ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO ESTABLISH A CAP BANK (N.J.S.… [transcript] (`2020-06-04_minutes_Minutes_faf86a.pdf` p.27) — "Abstain." (`2020-06-04_minutes_Minutes_faf86a.pdf` p.26)
  - 2020-06-04 ORD 3443: ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO ESTABLISH A CAP BANK (N.J.S.A. 40A: 4-45… [transcript] (`2020-06-04_minutes_Minutes_faf86a.pdf` p.28) — "Abstain." (`2020-06-04_minutes_Minutes_faf86a.pdf` p.28)
  - 2020-06-16 HEARING ORD 3441: Hearing on: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 673, E… [transcript] (`2020-06-16_minutes_Minutes_e93ae6.pdf` p.38) — "Abstain." (`2020-06-16_minutes_Minutes_e93ae6.pdf` p.38)
  - 2020-06-16 ORD 3441: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 673, ENTITLED VEHI… [transcript] (`2020-06-16_minutes_Minutes_e93ae6.pdf` p.39) — "Abstain." (`2020-06-16_minutes_Minutes_e93ae6.pdf` p.39)
  - 2020-09-15 RES 203-20: to Adopt the 2020 Municipal Budget as amended (Resolution No. 84-20 introduced May 5, 2020 & Public Hearing J… [transcript] (`2020-09-15_minutes_Minutes_385239.pdf` p.15) — "Just before I vote, I want to explain my vote. I'm abstaining, and I'm abstaining simply for the reason that the budget was developed and introduced prior to me taking office. So I abstain." (`2020-09-15_minutes_Minutes_385239.pdf` p.15)
  - 2020-10-06 RES 227-20: Coronavirus Aid, Relief, and Economic Security Act ("CARES Act")/ Reimbursement agreement [transcript] (`2020-10-06_minutes_Minutes_bdeaf2.pdf` p.106) — "Okay. I'm going to abstain." (`2020-10-06_minutes_Minutes_bdeaf2.pdf` p.106)
  - 2022-06-07 MINUTES: minutes from April 5th, 2022, April 19th, 2022, and May 3rd, 2022. COMMISSIONER EVANS: Move them. COMMISSIONE… [transcript] (`2022-06-07_minutes_BOC_Minutes_-_6-7-22_699aa6.pdf` p.7) — "I'm abstaining for April 19th, but the other minutes, aye." (`2022-06-07_minutes_BOC_Minutes_-_6-7-22_699aa6.pdf` p.7)
  - 2024-01-02 MINUTES: minutes for December 5th, 2023. Can I have a motion? COMMISSIONER PETRACCO: Move it. MADAM CLERK: I need a se… [transcript] (`2024-01-02_minutes_BOC_Minutes_-_1-2-24_087172.pdf` p.4) — "Abstain." (`2024-01-02_minutes_BOC_Minutes_-_1-2-24_087172.pdf` p.4)
  - 2024-02-20 MINUTES: minutes for January 16th, 2024. MAYOR SCARPELLI: Move it. COMMISSIONER EVANS: Second. [transcript] (`2024-02-20_minutes_BOC_Minutes_-_2-20-24_bcbe74.pdf` p.4) — "I abstain." (`2024-02-20_minutes_BOC_Minutes_-_2-20-24_bcbe74.pdf` p.4)
  - 2024-06-18 RES 172-24: Authorize the Purchasing Agent to purchase a CAT-Caterpillar Inc. Model 420 x e Backhoe Loader, 2024 model ye… [certified_grid] (`2024-06-18_resolution_BOC_Resolutions_-_6-18-24_c0631a.pdf` p.19)
  - 2024-07-16 RES 189-24: Authorize renewal of Club License / VFW Holding Co. of Nutley / Liquor License No. 0716-31-035-002 [certified_grid] (`2024-07-16_resolution_BOC_Resolutions_-_7-16-24_2e3b1c.pdf` p.8)
  - 2025-02-18 MINUTES: minutes for October 1st, 2024; October 15th, 2024; November 7th, 2024; November 21st, 2024; December 10th, 20… [transcript] (`2025-02-18_minutes_BOC_Meeting_Minutes_-_2-18-25_c2b935.pdf` p.5) — "I abstained from November 7th as well." (`2025-02-18_minutes_BOC_Meeting_Minutes_-_2-18-25_c2b935.pdf` p.5)
  - 2025-07-01 RES 182-25: NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners of the Township of Nutley, County of Essex, Stat… [certified_grid] (`2025-07-01_resolution_BOC_Resolutions_-_7-1-25_0359db.pdf` p.24) — "Abstain." (`2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf` p.139)
  - 2025-08-19 ORD 3597: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX… [legal_notice] (`undated_public_notice_2025_Public_Notices_O_2025_ORD_ADOPT_3597_FIX_SALARIES_NON-UNION_504c33.pdf` p.1)
  - 2026-01-20 ORD 3605: ORDINANCE PROVIDING FOR RENOVATIONS TO THE BOARD OF COMMISSIONER CHAMBERS AND RELATED SERVICES, IN AND BY THE… [transcript] (`2026-01-20_minutes_BOC_Minutes_-_1-20-26_f16d49.pdf` p.10) — "Abstain." (`2026-01-20_minutes_BOC_Minutes_-_1-20-26_f16d49.pdf` p.10)
  - 2026-02-03 ORD 3605: ORDINANCE PROVIDING FOR RENOVATIONS TO THE BOARD OF COMMISSIONER CHAMBERS AND RELATED SERVICES, IN AND BY THE… [certified_grid] (`2026-02-03_ordinance_BOC_Ord_3605_-_Adopt_134b8f.pdf` p.1) — "I abstain." (`2026-02-03_minutes_BOC_Minutes_-_2-3-26_5c4fde.pdf` p.11)
  - 2026-07-07 RES 168-26: 2025 Annual Report of Audit Recommendations / Affidavit [certified_grid] (`2026-07-07_resolution_BOC_Resolutions_-_7-7-26_c38cec.pdf` p.16) — "Abstain." (`2026-07-07_minutes_BOC_Minutes_-_7-7-26_e10b64.pdf` p.23)
  - 2026-07-07 RES 169-26: Resolution approving the Corrective Action Plan for the Annual Audit Report for calenda year 2025 [certified_grid] (`2026-07-07_resolution_BOC_Resolutions_-_7-7-26_c38cec.pdf` p.22) — "Abstain." (`2026-07-07_minutes_BOC_Minutes_-_7-7-26_e10b64.pdf` p.24)

### Commissioner elections, 2008-2024 (Essex County Clerk results, an outside record)

Five commissioners are elected at large every four years in May. Counts are as the Clerk's results pages (2008, 2012, 2016) and the results site the Clerk links to (2020, 2024) print them; the last two were never marked final there. 'On the Board afterwards' is read from the Board's own records, not from the ranking. Earlier elections are not on the Clerk's site.

- **2008-05-13** 2008 Non-Partisan Municipal Election: 20/20 reporting, 26,802 votes cast for commissioner (each voter may choose up to five); Essex County Clerk results page; last updated 04/15/2016 12:00 AM; https://www.essexclerk.com/Election/View/19
- **2012-05-08** 2012 Non-Partisan Municipal Election: 20/20 reporting, 22,903 votes cast for commissioner (each voter may choose up to five); Essex County Clerk results page; last updated 04/15/2016 04:13 PM; https://www.essexclerk.com/Election/View/41
- **2016-05-10** 2016 Municipal Election: 20/20 reporting, 21,425 votes cast for commissioner (each voter may choose up to five); Essex County Clerk results page; last updated 05/16/2016 10:52 AM; https://www.essexclerk.com/Election/View/62
- **2020-05-12** 2020 May Special Election: 1/2 reporting, 31,401 votes cast for commissioner (each voter may choose up to five); results site, not marked final (1 of 2 reporting units counted); last updated 5/15/2020 6:48:24 PM EDT; https://results.enr.clarityelections.com/NJ/Essex/103451/
- **2024-05-14** 2024 May Municipal: 20/21 reporting, 18,573 votes cast for commissioner (each voter may choose up to five); results site, not marked final (20 of 21 reporting units counted); last updated 5/22/2024 7:40:29 AM EDT; https://results.enr.clarityelections.com/NJ/Essex/121184/

| Election | Place | Candidate (as printed) | Votes | % | Member | On the Board afterwards | Line as printed |
|---|---|---|---|---|---|---|---|
| 2008-05-13 | 1 | Joanne COCCHIOLA | 4,734 | 17.66 | COCCHIOLA | yes | - Joanne COCCHIOLA 4,734 17.66% |
| 2008-05-13 | 2 | Mauro G. TUCCI | 3,927 | 14.65 | TUCCI | yes | - Mauro G. TUCCI 3,927 14.65% |
| 2008-05-13 | 3 | Thomas J. EVANS | 3,744 | 13.97 | EVANS | yes | - Thomas J. EVANS 3,744 13.97% |
| 2008-05-13 | 4 | Alphonse 'Al' PETRACCO | 3,471 | 12.95 | PETRACCO | yes | - Alphonse 'Al' PETRACCO 3,471 12.95% |
| 2008-05-13 | 5 | Joseph P. SCARPELLI | 3,000 | 11.19 | SCARPELLI | yes | - Joseph P. SCARPELLI 3,000 11.19% |
| 2008-05-13 | 6 | Carmen A. ORECHIO | 2,971 | 11.08 | ORECHIO | no | - Carmen A. ORECHIO 2,971 11.08% |
| 2008-05-13 | 7 | Natale 'Natty' FERRARA | 1,865 | 6.96 |  | not a Board member in the records | - Natale 'Natty' FERRARA 1,865 6.96% |
| 2008-05-13 | 8 | Sal OLIVIO | 1,524 | 5.69 |  | not a Board member in the records | - Sal OLIVIO 1,524 5.69% |
| 2008-05-13 | 9 | Frank TURANO | 1,509 | 5.63 |  | not a Board member in the records | - Frank TURANO 1,509 5.63% |
| 2012-05-08 | 1 | Alphonse 'Al' PETRACCO | 3,727 | 16.27 | PETRACCO | yes | - Alphonse 'Al' PETRACCO 3,727 16.27% |
| 2012-05-08 | 2 | Joseph P. SCARPELLI | 3,714 | 16.22 | SCARPELLI | yes | - Joseph P. SCARPELLI 3,714 16.22% |
| 2012-05-08 | 3 | Thomas J. EVANS | 3,402 | 14.85 | EVANS | yes | - Thomas J. EVANS 3,402 14.85% |
| 2012-05-08 | 4 | Mauro G. TUCCI | 3,266 | 14.26 | TUCCI | yes | - Mauro G. TUCCI 3,266 14.26% |
| 2012-05-08 | 5 | Steven ROGERS | 2,078 | 9.07 | ROGERS | yes | - Steven ROGERS 2,078 9.07% |
| 2012-05-08 | 6 | Frederick SCALERA | 1,950 | 8.51 |  | not a Board member in the records | - Frederick SCALERA 1,950 8.51% |
| 2012-05-08 | 7 | John CAFONE | 1,890 | 8.25 |  | not a Board member in the records | - John CAFONE 1,890 8.25% |
| 2012-05-08 | 8 | Kenneth J. REILLY | 1,433 | 6.26 |  | not a Board member in the records | - Kenneth J. REILLY 1,433 6.26% |
| 2012-05-08 | 9 | Sanford 'Sam' FLEITELL | 1,400 | 6.11 |  | not a Board member in the records | - Sanford 'Sam' FLEITELL 1,400 6.11% |
| 2016-05-10 | 1 | Joseph P. SCARPELLI | 3,615 | 16.87 | SCARPELLI | yes | NP - Joseph P. SCARPELLI 3,615 16.87% |
| 2016-05-10 | 2 | Alphonse Al PETRACCO | 3,265 | 15.24 | PETRACCO | yes | NP - Alphonse Al PETRACCO 3,265 15.24% |
| 2016-05-10 | 3 | Thomas J. EVANS | 3,201 | 14.94 | EVANS | yes | NP - Thomas J. EVANS 3,201 14.94% |
| 2016-05-10 | 4 | Mauro G. TUCCI | 3,170 | 14.8 | TUCCI | yes | NP - Mauro G. TUCCI 3,170 14.80% |
| 2016-05-10 | 5 | Steven L. ROGERS | 3,080 | 14.38 | ROGERS | yes | NP - Steven L. ROGERS 3,080 14.38% |
| 2016-05-10 | 6 | John V. KELLY III | 2,487 | 11.61 | KELLY | no | NP - John V. KELLY III 2,487 11.61% |
| 2016-05-10 | 7 | Frank CONTELLA | 1,281 | 5.98 |  | not a Board member in the records | NP - Frank CONTELLA 1,281 5.98% |
| 2016-05-10 | 8 | Sanford Sam D. FLEITELL | 1,278 | 5.96 |  | not a Board member in the records | NP - Sanford Sam D. FLEITELL 1,278 5.96% |
| 2020-05-12 | 1 | Joseph P. Scarpelli | 4,586 | 14.6 | SCARPELLI | yes | NON - Joseph P. Scarpelli 4,586 14.60% |
| 2020-05-12 | 1 | Mauro G. Tucci | 4,586 | 14.6 | TUCCI | yes | NON - Mauro G. Tucci 4,586 14.60% |
| 2020-05-12 | 3 | Alphonse (Al) Petracco | 4,549 | 14.49 | PETRACCO | yes | NON - Alphonse (Al) Petracco 4,549 14.49% |
| 2020-05-12 | 4 | Thomas J. Evans | 3,379 | 10.76 | EVANS | yes | NON - Thomas J. Evans 3,379 10.76% |
| 2020-05-12 | 5 | John V. Kelly III | 2,922 | 9.31 | KELLY | yes | NON - John V. Kelly III 2,922 9.31% |
| 2020-05-12 | 6 | Maria Hamlin | 2,870 | 9.14 |  | not a Board member in the records | NON - Maria Hamlin 2,870 9.14% |
| 2020-05-12 | 7 | Daniel A. Carnicella | 2,227 | 7.09 |  | not a Board member in the records | NON - Daniel A. Carnicella 2,227 7.09% |
| 2020-05-12 | 8 | Sanford (Sam) D. Fleitell | 1,775 | 5.65 |  | not a Board member in the records | NON - Sanford (Sam) D. Fleitell 1,775 5.65% |
| 2020-05-12 | 9 | Christopher Cullari | 1,479 | 4.71 |  | not a Board member in the records | NON - Christopher Cullari 1,479 4.71% |
| 2020-05-12 | 10 | Lorenzo E. Marchese, Jr. | 1,134 | 3.61 |  | not a Board member in the records | NON - Lorenzo E. Marchese, Jr. 1,134 3.61% |
| 2020-05-12 | 11 | Frank Contella | 945 | 3.01 |  | not a Board member in the records | NON - Frank Contella 945 3.01% |
| 2020-05-12 | 12 | Carmine Alessio | 793 | 2.53 |  | not a Board member in the records | NON - Carmine Alessio 793 2.53% |
| 2024-05-14 | 1 | John V. KELLY, III | 3,223 | 17.35 | KELLY | yes | John V. KELLY, III 3,223 17.35% |
| 2024-05-14 | 2 | Alphonse ''Al'' PETRACCO | 3,062 | 16.49 | PETRACCO | yes | Alphonse ''Al'' PETRACCO 3,062 16.49% |
| 2024-05-14 | 3 | Joseph P. SCARPELLI | 2,986 | 16.08 | SCARPELLI | yes | Joseph P. SCARPELLI 2,986 16.08% |
| 2024-05-14 | 4 | Mauro G. TUCCI | 2,929 | 15.77 | TUCCI | yes | Mauro G. TUCCI 2,929 15.77% |
| 2024-05-14 | 5 | Thomas J. EVANS | 2,615 | 14.08 | EVANS | yes | Thomas J. EVANS 2,615 14.08% |
| 2024-05-14 | 6 | Maria HAMLIN | 2,447 | 13.18 |  | not a Board member in the records | Maria HAMLIN 2,447 13.18% |
| 2024-05-14 | 7 | Dr. Lorenzo MARCHESE, Jr. | 1,311 | 7.06 |  | not a Board member in the records | Dr. Lorenzo MARCHESE, Jr. 1,311 7.06% |



## 3. Mayors and department directors

Under the commission form (N.J.S.A. 40:72-6, quoted in section 10) the Board chooses its Mayor and assigns each member a department at its first meeting after the May election.

| Office | Person | From | To | Record says | Source |
|---|---|---|---|---|---|
| Mayor | Joanne Cocchiola | 2008-01-02 | 2008-05-20 | "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola" | `2008-01-02_agenda_Agenda_3b70fc.pdf` p.1 |
| Mayor | Joanne Cocchiola | 2008-05-20 | 2012-01-31 | "Joanne Cocchiola be appointed as Mayor of the Township of Nutley" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.4 |
| Mayor | Mauro G. Tucci | 2012-01-31 | 2012-05-15 | "Mauro G. Tucci be and is hereby appointed Mayor of the Township of Nutley effective January 31, 2012 and through the remainder of" | `2012-01-17_minutes_Minutes_5f3800.pdf` p.13 |
| Mayor | Alphonse Petracco | 2012-05-15 | 2016-05-17 | "Alphonse Petracco be appointed as mayor of the township of Nutley" | `2012-05-15_minutes_Minutes_02b658.pdf` p.21 |
| Mayor | Joseph P. Scarpelli | 2016-05-17 | 2020-05-19 | "Joseph P. Scarpelli be appointed as Mayor ofthe Township ofNutley" | `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.1 |
| Mayor | Mauro G. Tucci | 2020-05-19 | 2022-05-17 | "Mauro G. Tucci be appointed as Mayor of the Township of Nutley, serving for two (2) years out of the four-(4) year term, from May 19, 2020 through Ma…" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.1 |
| Mayor | Joseph P. Scarpelli | 2022-05-17 | 2024-05-21 | "Joseph P. Scarpelli be appointed as Mayor of the Township of Nutley, serving for two (2) years out of the four-(4) year term, from May 17, 2022 throu…" | `2022-05-17_resolution_BOC_Resolutions_-_5-17-22_a7f342.pdf` p.1 |
| Mayor | John V. Kelly, III | 2024-05-21 | present | "John V. Kelly, III be appointed as Mayor of the Township of Nutley" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1 |
| Director of Parks and Public Property | Mauro G. Tucci | 2008-05-06 | 2008-05-20 | "I, Commissioner Mauro G. Tucci, Director of Parks and Public Property of the Township of Nutley" | `2008-05-06_minutes_Minutes_8e30fb.pdf` p.7 |
| Director of Parks and Public Property | Mauro G. Tucci | 2008-05-20 | 2012-05-15 | "Mauro G. Tucci be appointed as Director of Parks and Public Property" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.4 |
| Director of Parks and Public Property | Mauro G. Tucci | 2012-05-15 | 2016-05-17 | "Mauro G. Tucci be appointed as director of parks and public property" | `2012-05-15_minutes_Minutes_02b658.pdf` p.25 |
| Director of Parks and Public Property | Mauro G. Tucci | 2016-05-17 | 2020-05-19 | "Mauro G. Tucci be appointed as Director of Parks and Public Property" | `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.3 |
| Director of Parks and Public Property | Mauro G. Tucci | 2020-05-19 | 2024-05-21 | "Mauro G. Tucci be appointed as Director of Parks and Public Property" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.6 |
| Director of Parks and Public Property | Mauro G. Tucci | 2024-05-21 | present | "Mauro G. Tucci be appointed as Director of Parks and Public Property" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.3 |
| Director of Public Affairs | Joanne Cocchiola | 2008-01-02 | 2008-05-20 | "Mayor Cocchiola/Department of Public Affairs/December 2007" | `2008-01-02_agenda_Agenda_3b70fc.pdf` p.1 |
| Director of Public Affairs | Joanne Cocchiola | 2008-05-20 | 2012-01-31 | "Joanne Cocchiola be appointed as Director of Public Affairs" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.5 |
| Director of Public Affairs | Thomas J. Evans | 2012-01-31 | 2012-05-15 | "there's consensus that Commissioner Evans can oversee that department" | `2012-01-17_minutes_Minutes_5f3800.pdf` p.86 |
| Director of Public Affairs | Steven L. Rogers | 2012-05-15 | 2016-05-17 | "Steven Rogers be appointed as Director of Public Affairs" | `2012-05-15_minutes_Minutes_02b658.pdf` p.79 |
| Director of Public Affairs | Steven L. Rogers | 2016-05-17 | 2020-05-19 | "Steven L. Rogers be appointed as Director of Public Affairs" | `2016-05-17_resolution_Resolutions_b9493b.pdf` p.2 |
| Director of Public Affairs | John V. Kelly, III | 2020-05-19 | 2024-05-21 | "John V. Kelly, III be appointed as Director of Public Affairs" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.2 |
| Director of Public Affairs | John V. Kelly, III | 2024-05-21 | present | "John V. Kelly, III be appointed as Director of Public Affairs" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.6 |
| Director of Public Safety | Alphonse Petracco | 2008-05-20 | 2012-05-15 | "Alphonse Petracco be appointed as Director of Public Safety" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.4 |
| Director of Public Safety | Alphonse Petracco | 2012-05-15 | 2016-05-17 | "Alphonse Petracco be appointed director of public safety" | `2012-05-15_minutes_Minutes_02b658.pdf` p.28 |
| Director of Public Safety | Alphonse Petracco | 2016-05-17 | 2020-05-19 | "Alphonse Petracco be appointed as Director of Public Safety" | `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.5 |
| Director of Public Safety | Alphonse Petracco | 2020-05-19 | 2024-05-21 | "Alphonse Petracco be appointed as Director of Public Safety" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.4 |
| Director of Public Safety | Alphonse Petracco | 2024-05-21 | present | "Alphonse Petracco be appointed as Director of Public Safety" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.5 |
| Director of Public Works | Peter C. Scarpelli | 2008-01-15 | 2008-05-20 | "Commissioner Scarpelli/Department of Public Works/Various/August - December 2007" | `2008-01-15_agenda_Agenda_b29c0e.pdf` p.1 |
| Director of Public Works | Joseph P. Scarpelli | 2008-05-20 | 2012-05-15 | "Joseph P. Scarpelli be appointed as Director of Public Works" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.4 |
| Director of Public Works | Joseph P. Scarpelli | 2012-05-15 | 2016-05-17 | "Joseph P. Scarpelli be appointed as director of public works" | `2012-05-15_minutes_Minutes_02b658.pdf` p.27 |
| Director of Public Works | Joseph P. Scarpelli | 2016-05-17 | 2020-05-19 | "Joseph P. Scarpelli be appointed as Director of Public Works" | `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.6 |
| Director of Public Works | Joseph P. Scarpelli | 2020-05-19 | 2024-05-21 | "Joseph P. Scarpelli be appointed as Director of Public Works" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.5 |
| Director of Public Works | Joseph P. Scarpelli | 2024-05-21 | present | "Joseph P. Scarpelli be appointed as Director of Public Works" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.4 |
| Director of Revenue and Finance | Thomas J. Evans | 2008-05-20 | 2012-05-15 | "Thomas J. Evans be appointed as Director of Revenue and Finance" | `2008-05-20_minutes_Minutes_19e5f3.pdf` p.4 |
| Director of Revenue and Finance | Thomas J. Evans | 2012-05-15 | 2016-05-17 | "Thomas J. Evans be appointed as director of revenue and finance" | `2012-05-15_minutes_Minutes_02b658.pdf` p.26 |
| Director of Revenue and Finance | Thomas J. Evans | 2016-05-17 | 2020-05-19 | "Thomas J. Evans be appointed as Director of Revenue and Finance" | `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.4 |
| Director of Revenue and Finance | Thomas J. Evans | 2020-05-19 | 2024-05-21 | "Thomas J. Evans be appointed as Director of Revenue and Finance" | `2020-05-19_resolution_Resolutions_975d1e.pdf` p.3 |
| Director of Revenue and Finance | Thomas J. Evans | 2024-05-21 | present | "Thomas J. Evans be appointed as Director of Revenue and Finance" | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.2 |

### 3.1 The same offices as the Township's annual audits record them (2009–2025)

Each annual audit has a schedule, "Officials in Office and Surety Bonds", naming the commissioners with their titles and the dates of any change during the year. It is the auditor's record, not the Board's, and it covers years whose minutes are not online. Titles are verbatim, so scanned audits keep their OCR errors (for example "05/08112" for 05/08/12). Where a schedule dates a change it can differ from the Board's records above: the 2012 schedule dates the change of Mayor to 05/08/12, the day of the election, while the Board reorganized on 2012-05-15; the 2011 schedule ends Mayor Cocchiola's term on 12/30/11, the 2012 schedule and the minutes on 01/31/12. Years in which a schedule leaves out an office-holder are listed in section 8.6.

| Audit year | Name | Title (verbatim) | Source |
|---|---|---|---|
| 2009 | Joanne Cocchiola | Mayor; Director of Public Affairs | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Alphonse Petracco | Director of Public Safety | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2010 | Joanne Cocchiola | Mayor; Director of Public Affairs | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Alphonse Petracco | Director of Public Safety | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2011 | Joanne Cocchiola | Mayor; Director of Public Affairs (to 12/30/11) | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Alphonse Petracco | Director of Public Safety | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2012 | Alphonse Petracco | Mayor (from 05/08112), Director of Public Safety | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Mauro G. Tucci | Mayor (from 01131112 to 05/08/12), Director of Parks and Public Property | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Joanne Cocchiola | Mayor and Director of Public Affairs (to 01131112) | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Thomas J. Evans | Director of Revenue and Finance; Acting Director of Public Affairs (from 01131112 to 05/08/12) | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Steven L. Rogers | Director of Public Affairs (from 05/08/12) | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2013 | Alphonse Petracco | Mayor, Director of Public Safety | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2014 | Alphonse Petracco | Mayor, Director of Public Safety | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Joseph P. Scarpelli | Director of Public Works | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2015 | Alphonse Petracco | Mayor, Director of Public Safety | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Dr. Joseph P. Scarpelli | Director of Public Works | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2016 | Alphonse Petracco | Mayor, Director of Public Safety | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Dr. Joseph P. Scarpelli | Director of Public Works | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2017 | Dr. Joseph P. Scarpelli | Mayor, Director of Public Works | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Alphonse Petracco | Director of Public Safety | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2018 | Dr. Joseph P. Scarpelli | Mayor, Director of Public Works | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Alphonse Petracco | Director of Public Safety | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2019 | Dr. Joseph P. Scarpelli | Mayor, Director of Public Works | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Alphonse Petracco | Director of Public Safety | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2020 | Dr. Joseph P. Scarpelli | Mayor, Director of Public Works | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Steven L. Rogers | Director of Public Affairs | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Alphonse Petracco | Director of Public Safety | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2021 | Mauro G. Tucci | Mayor, Director of Parks and Public Property | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | John V. Kelly, III | Director of Public Affairs | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Alphonse Petracco | Director of Public Safety | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Dr. Joseph P. Scarpelli | Director of Public Works | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2022 | Dr. Joseph P. Scarpelli | Mayor (from 5/17/22), Director of Public Works | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Mauro G. Tucci | Mayor (to 5/16/22), Director of Parks and Public Property | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | John V. Kelly, III | Director of Public Affairs | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Alphonse Petracco | Director of Public Safety | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2023 | Dr. Joseph P. Scarpelli | Mayor, Director of Public Works | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | John V. Kelly, III | Director of Public Affairs | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Alphonse Petracco | Director of Public Safety | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2024 | John V. Kelly, III | Mayor, Director of Public Affairs | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Alphonse Petracco | Director of Public Safety | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Dr. Joseph P. Scarpelli | Director of Public Works | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2025 | John V. Kelly, III | Mayor, Director of Public Affairs | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Thomas J. Evans | Director of Revenue and Finance | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Alphonse Petracco | Director of Public Safety | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Dr. Joseph P. Scarpelli | Director of Public Works | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Mauro G. Tucci | Director of Parks and Public Property | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |


The Township's appointed officers in the same schedules (clerk, chief financial officer, attorney, magistrate, administrator; full list in `audit_officers.csv`):

| Audit year | Name | Title (verbatim) | Source |
|---|---|---|---|
| 2009 | Evelyn Rosario-Garcia | Township Clerk | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Rosemary Costa | Chief Financial Officer | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Michael Viola | Magistrate | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Kevin Harkins | Township Attorney | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2009 | Alan Genitempo | Assistant Township Attorney There is a Public Employee Dishonesty Bond with the Suburban Essex Municipal Joint Insuranc… | `undated_financial_2009_Audit_b42859.pdf` p.72 |
| 2010 | Evelyn Rosario | Township Clerk | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Rosemary Costa | Chief Financial Officer | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Michael Viola | Magistrate | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Kevin Harkins | Township Attorney | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2010 | Alan Genitempo | Assistant Township Attorney | `undated_financial_2010_Audit_6721c1.pdf` p.73 |
| 2011 | Evelyn Rosario | Township Clerk | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Rosemary Costa | Chief Financial Officer | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Joanne Cocchiola | Magistrate (from 12/30/11) | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Michael Viola | Magistrate (to 11128/11) | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Kevin Harkins | Township Attorney | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2011 | Alan Genitempo | Assistant Township Attorney | `undated_financial_2011_Audit_dae8db.pdf` p.70 |
| 2012 | Evelyn Rosario | Township Clerk | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Rosemary Costa | Chief Financial Officer | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Joanne Cocchiola | Magistrate (from 01131/12) | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Kevin Harkins | Township Attorney | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2012 | Alan Genitempo | Assistant Township Attorney | `undated_financial_2012_Audit_c5f3f8.pdf` p.69 |
| 2013 | Evelyn Rosario | Township Clerk | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Rosemary Costa | Chief Financial Officer; Tax Collector (from 07/01ll3) | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Joanne Cocchiola | Magistrate | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Kevin Harkins | Township Attorney | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2013 | Alan Genitempo | Assistant Township Attorney | `undated_financial_2013_Audit_daea24.pdf` p.70 |
| 2014 | Eleni Pettas | Township Clerk (frorn October 2014) | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Evelyn Rosario | Townslrip Clerk (through September 2014) | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Joanne Cocchiola | Magistrate | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2014 | Alan Genitempo | Township Attorney | `undated_financial_2014_Audit_63f5a5.pdf` p.70 |
| 2015 | EleniPettas | Township Clerk | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Joanne Cocchiola | Magistrate | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Patricia Conroy | M unicipal Couft Administrator | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2015 | Alan Genitempo | Township Attorney | `undated_financial_2015_Audit_1d28e2.pdf` p.79 |
| 2016 | Eleni Pettas | Township Clerk | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Joanne Cocchiola | Magistrate | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2016 | Alan Genitempo | Township Attorney | `undated_financial_2016_Audit_7c8325.pdf` p.80 |
| 2017 | Eleni Pettas | Township Clerk | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Joanne Cocchiola | Magistrate | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2017 | Alan Genitempo | Township Attorney | `undated_financial_2017_Audit_c752aa.pdf` p.81 |
| 2018 | Eleni Pettas | Township Clerk | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Joanne Cocchiola | Magistrate | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2018 | Alan Genitempo | Township Attorney | `undated_financial_2018_Audit_529168.pdf` p.85 |
| 2019 | Eleni Pettas | Township Clerk | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Joanne Cocchiola | Magistrate | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2019 | Alan Genitempo | Township Attorney | `undated_financial_2019_Audit_3c852e.pdf` p.88 |
| 2020 | Eleni Pettas | Township Clerk | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Joanne Cocchiola | Magistrate | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2020 | Alan Genitempo | Township Attorney | `undated_financial_2020_Audit_8f0547.pdf` p.90 |
| 2021 | Eleni Pettas | Township Clerk | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Rosemary Costa | Chief Financial Officer; Tax Collector | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Joanne Cocchiola | Magistrate | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2021 | Alan Genitempo | Township Attorney | `undated_financial_2021_Audit_5d461b.pdf` p.91 |
| 2022 | Eleni Pettas | Township Clerk | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | John Ditinyak | Chief Financial Officer (from 3/1/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Rosemary Costa | Chief Financial Officer; Tax Collector (to 2/28/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Alan Genitempo | Magistrate (from 2/15/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Joanne Cocchiola | Magistrate (to 1/14/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Jonathan Bruno | Township Attorney (from 2/15/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2022 | Alan Genitempo | Township Attorney (to 2/14/22) | `undated_financial_2022_Audit_71a61f.pdf` p.89 |
| 2023 | Eleni Pettas | Township Clerk | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Stephanie Santana | Chief Financial Officer (from 4/5/2024) | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Heather McNamara | Chief Financial Officer (from 1/23/24 to 4/5/2024) | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | John Ditinyak | Chief Financial Officer (to 1/2/24) | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Alan Genitempo | Magistrate | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2023 | Jonathan Bruno | Township Attorney | `undated_financial_2023_Audit_61eaa6.pdf` p.87 |
| 2024 | Eleni Pettas | Township Clerk | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Stephanie Santana | Chief Financial Officer (from 4/5/2024) | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Heather McNamara | Chief Financial Officer (from 1/23/24 to 4/5/2024) | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | John Ditinyak | Chief Financial Officer (to 1/2/24) | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Alan Genitempo | Magistrate | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2024 | Jonathan Bruno | Township Attorney | `undated_financial_2024_Audit_1ec713.pdf` p.87 |
| 2025 | Eleni Pettas | Township Clerk | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Stephanie Santana | Chief Financial Officer | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Alan Genitempo | Magistrate | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |
| 2025 | Jonathan Bruno | Township Attorney | `undated_financial_2025_Audit_14b4b2.pdf` p.87 |

### 3.2 The Township website's roster since 1912 and its list of mayors

The Township's website publishes a roster of the Board of Commissioners and a list of the Township's mayors, each "1912 to Present" (`undated_township_page_board-of-commissioners-1912-to-present.html` p.1, `undated_township_page_township-of-nutley-mayors.html` p.1). They are the Township's own lists, not Board records. Their years are copied as printed, including periods printed with no end year ("2000-"). The roster prints years for 15 of its 47 names. A member is matched by full name only. The roster also lists earlier commissioners who share a member's surname (Carl A. Orechio, 1956-1968; Frank A. Cocchiola, 1972-2000; John V. Kelly, 1988-1996; George A. Rogers, no years printed). The lists do not say whether any of them are related, and this report does not either.

| Member | Roster (as printed) | Mayor (as printed) | The online record | Set side by side |
|---|---|---|---|---|
| Carmen A. Orechio | 1968-2008 | 1992 - 1996; 1980 - 1984; 1972 - 1976 | before the online records (2008) to 2008-05-20 | agrees |
| Joanne Cocchiola | 2000-January 2012 | 2004 - January 2012 | before the online records (2008) to 2012-01-31; Mayor 2008-01-02 to 2008-05-20; 2008-05-20 to 2012-01-31 | agrees |
| Mauro G. Tucci | 2000- | 2020 - May 2022; February - May 2012 | before the online records (2008) to present; Mayor 2012-01-31 to 2012-05-15; 2020-05-19 to 2022-05-17 | agrees |
| Thomas J. Evans | 2003- |  | before the online records (2008) to present | agrees |
| Peter C. Scarpelli | 1983-2008 | 2000 - 2004 | before the online records (2008) to 2008-05-20 | agrees |
| Joseph P. Scarpelli | 2008- | May 2022 - 2024; 2016 - 2020 | 2008-05-20 to present; Mayor 2016-05-17 to 2020-05-19; 2022-05-17 to 2024-05-21 | agrees |
| Alphonse Petracco | 2008- | 2012 - 2016 | 2008-05-20 to present; Mayor 2012-05-15 to 2016-05-17 | agrees |
| Steven L. Rogers | 2012-2020 |  | 2012-05-15 to 2020-05-19 | agrees |
| John V. Kelly, III | 2020- | 2024 - | 2020-05-19 to present; Mayor 2024-05-21 to present | agrees |


- The website prints Mauro G. Tucci's period as Mayor as "February - May 2012"; the record dates it from 2012-01-31 (`2012-01-17_minutes_Minutes_5f3800.pdf` p.13).

The roster's years start before the online record for these members: Carmen A. Orechio "1968-2008"; Peter C. Scarpelli "1983-2008"; Joanne Cocchiola "2000-January 2012"; Mauro G. Tucci "2000-"; Thomas J. Evans "2003-". The record itself starts in 2008, so those first years cannot be checked against it.


The whole roster, row by row as printed (names only where the page prints no years):

| Name | Years served (as printed) |
|---|---|
| Abram Blum |  |
| Carl A. Orechio | 1956-1968 |
| Henry T. Lefferts |  |
| Henry L. Gundersdorff |  |
| Arthur R. Carr |  |
| William L. Callanan |  |
| Emil Diebitsch |  |
| Carmen A. Orechio | 1968-2008 |
| Ambrose S. Wildey |  |
| Henry G. Ludwig |  |
| Ernest P. Cook |  |
| Frank A. Cocchiola | 1972-2000 |
| Albert E. Howe |  |
| Jerry J. Amiano |  |
| Rudolph G. Schaaf |  |
| Ernest R. Piro |  |
| Francis T. Stager |  |
| Peter C. Scarpelli | 1983-2008 |
| Harry O'Coughlan |  |
| John V. Kelly | 1988-1996 |
| G.R.B. Symonds |  |
| Walter A. Smith | 1988-1996 |
| Raleigh S. Rife |  |
| Garry J. Furnari | 1996-2003 |
| Charles A. Sherwood |  |
| Sam P. Battaglia | 1996-2000 |
| Walter F. Reinheimer |  |
| Joanne Cocchiola | 2000-January 2012 |
| Frederick H. Young |  |
| Mauro G. Tucci | 2000- |
| A. Theodore DeMuro |  |
| Thomas J. Evans | 2003- |
| George A. Rogers |  |
| Joseph P. Scarpelli | 2008- |
| Edgar H. Bostock |  |
| Alphonse Petracco | 2008- |
| Joseph Blum |  |
| Steven L. Rogers | 2012-2020 |
| Chester A. Shannon |  |
| John V. Kelly, III | 2020- |
| Ralph B. Olsen |  |
| William J. Jernick |  |
| Charles Young |  |
| John H. Lucy |  |
| Harry W. Chenoweth |  |
| Robert B Anderson |  |
| Edgar W. Wright |  |


The list of mayors, as printed:

| Name | Years as Mayor (as printed) |
|---|---|
| John V. Kelly, III | 2024 - |
| Dr. Joseph P. Scarpelli | May 2022 - 2024; 2016 - 2020 |
| Mauro G. Tucci | 2020 - May 2022; February - May 2012 |
| Alphonse Petracco | 2012 - 2016 |
| Joanne Cocchiola | 2004 - January 2012 |
| Peter C. Scarpelli | 2000 - 2004 |
| Gary J. Furnari | 1996 - 2000 |
| Carmen A. Orechio | 1992 - 1996; 1980 - 1984; 1972 - 1976 |
| John V. Kelly | 1988 - 1992 |
| Harry W. Chenoweth | 1984 - 1988; 1976 - 1980; 1968 - 1972; 1964 - 1968; 1960 - 1964; 1956 - 1960; 1952 - 1956 |
| William J. Jernick | 1948 - 1952; 1944 - 1948 |
| Charles A. Sherwood | 1940 - 1944 |
| Frederick H. Young | 1936 - 1940 |
| William F. Reinheimer | 1932 - 1936 |
| Ernest P. Cook | 1928 - 1932; 1920 - 1924 |
| Francis T. Stager | 1924 - 1928 |
| Emil Diebitsch | 1916 - 1920 |
| Abram Blum | 1912 - 1916 |


Both lists are in `reports/township_roster.csv`.


## 4. How the Board votes

- Roll calls in the ledger: **9,334**. Every member present voted AYE in **9,168** (**98.2%**).
- Roll calls with at least one NAY: **11**. Roll calls with at least one ABSTAIN: **156**.

| Year | Roll calls | with a NAY | with an ABSTAIN |
|---|---|---|---|
| 2008 | 392 | 0 | 5 |
| 2009 | 555 | 2 | 5 |
| 2010 | 464 | 0 | 11 |
| 2011 | 477 | 0 | 7 |
| 2012 | 539 | 2 | 12 |
| 2013 | 491 | 2 | 9 |
| 2014 | 505 | 0 | 24 |
| 2015 | 583 | 0 | 9 |
| 2016 | 526 | 0 | 12 |
| 2017 | 539 | 1 | 10 |
| 2018 | 555 | 1 | 3 |
| 2019 | 523 | 2 | 3 |
| 2020 | 484 | 0 | 15 |
| 2021 | 510 | 0 | 2 |
| 2022 | 520 | 0 | 4 |
| 2023 | 529 | 0 | 2 |
| 2024 | 355 | 0 | 7 |
| 2025 | 503 | 0 | 12 |
| 2026 | 284 | 1 | 4 |


### Every roll call with a NAY vote

A name under *Not read* means that member's response on this roll call was not captured, so the roll call is incomplete: the full tally cannot be stated from the ledger (see `vote_exceptions`).

| Date | Measure | Summary | AYE | NAY | ABSTAIN | ABSENT | Not read | Read from | Source |
|---|---|---|---|---|---|---|---|---|---|
| 2009-01-20 | UNIDENTIFIED 2009-01-20#10 | a contract for furnishing and delivering one Tactical Truck be and is hereby awarded to Sirchie Acquisition Company LLC d/b/a Sirchie Finger Print La… | COCCHIOLA, EVANS, PETRACCO, SCARPELLI | TUCCI |  |  |  | transcript | `2009-01-20_minutes_Minutes_1da5e7.pdf` p.23 |
| 2009-12-01 | RES 302-09 | Award Contract Non-Fair & Open Contract/Consulting Services/The Rodgers Group, LLC, P.O. Box 831, Island Heights, NJ 08732/Not to Exceed $34,000.00 | COCCHIOLA, PETRACCO, SCARPELLI, TUCCI | EVANS |  |  |  | minutes_summary | `2009-12-01_minutes_Minutes_d72225.pdf` p.3 |
| 2012-01-17 | RES 21-12 | Fill Vacancy Office of the Mayor/Effective January 31, 2012 | PETRACCO, SCARPELLI, TUCCI | EVANS | COCCHIOLA |  |  | certified_grid | `2012-01-17_minutes_Minutes_5f3800.pdf` p.114 |
| 2012-11-20 | ORD 3223 | "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMENT AND ORGANIZATION OF THE POLICE DEPART… | PETRACCO, SCARPELLI | EVANS, ROGERS, TUCCI |  |  |  | transcript | `2012-11-20_minutes_Minutes_b8d3fb.pdf` p.9 |
| 2013-02-05 | RES 46-13 | Award Professional Services Contract/"Analysis of the Nutley Police Department/SDM Protective Consulting, LLC, 5 Fieldstone Court, East Hanover, NJ 0… | EVANS, SCARPELLI | ROGERS |  | PETRACCO, TUCCI |  | certified_grid | `2013-02-05_minutes_Minutes_218f32.pdf` p.77 |
| 2013-03-19 | ORD 3229 | AN ORDINANCE TO AMEND AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE OF NEW JER… | EVANS, ROGERS, SCARPELLI, TUCCI | PETRACCO |  |  |  | transcript | `2013-03-19_minutes_Minutes_6981a6.pdf` p.69 |
| 2017-09-19 | RES 209-17 | Approve Change Order / Cleary, Giacobbe, Alfieri, Jacobs, LLC / Amount of $2,044.00 | EVANS, PETRACCO, ROGERS, SCARPELLI | TUCCI |  |  |  | certified_grid | `2017-09-19_resolution_Resolutions_f27a33.pdf` p.13 |
| 2018-09-18 | ORD 3398 | ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 96, ENTITLED "LENGTH OF SERVICE AWARDS PROGRAM" | PETRACCO, ROGERS, SCARPELLI, TUCCI | EVANS |  |  |  | certified_grid | `2018-09-18_ordinance_Ord_3398_Intro_db749c.pdf` p.6 |
| 2019-02-19 | ORD 3411 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… |  | EVANS, PETRACCO, ROGERS, SCARPELLI, TUCCI |  |  |  | transcript | `2019-02-19_minutes_Minutes_cfc2ee.pdf` p.38 |
| 2019-02-19 | ORD 3412 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… |  | EVANS, PETRACCO, ROGERS, SCARPELLI, TUCCI |  |  |  | transcript | `2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41 |
| 2026-09-15 | RES 254-26 | Municipal and State support for timely regulation of Artificial Intelligence Technology to protect public health, safety, and welfare | EVANS, PETRACCO, SCARPELLI, TUCCI | KELLY |  |  |  | certified_grid | `2026-09-15_resolution_BOC_Resolutions_-_9-15-26_db4d6b.pdf` p.25 |


### Reasons on record for abstaining or voting against

Of the **172** abstentions and votes against in the ledger, the records online print a reason, or somebody telling the member to abstain, for **41**. For the others the record has only the answer. The words are the speaker's; whether a member had to abstain is not something this report decides.

| Date | Measure | Summary | Member | Vote | Words on the record |
|---|---|---|---|---|---|
| 2010-03-16 | RES 70-10 | Authorize Change Order No. 2/Smith Sondy, 150 Anderson Avenue, Wallington NJ, 07057/Resurfacing of Bloomfield… | COCCHIOLA | ABSTAIN | "I recuse myself due to conflict." (`2010-03-16_minutes_Minutes_df5af5.pdf` p.53) |
| 2010-04-22 | RES 103-10 | Waive Permit Fees/American National Red Cross | EVANS | ABSTAIN | "I abstain; I'm a member of the --" (`2010-04-22_minutes_Minutes_c4f430.pdf` p.28) |
| 2010-07-06 | RES 183-10 | Amending Resolution No. 100-10/Deferred Compensation | COCCHIOLA | ABSTAIN | the minutes: "Commissioner Evans and Mayor Cocchiola abstained due to conflict." (`2010-07-06_minutes_Minutes_597f66.pdf` p.4) |
| 2010-07-06 | RES 183-10 | Amending Resolution No. 100-10/Deferred Compensation | EVANS | ABSTAIN | the minutes: "Commissioner Evans and Mayor Cocchiola abstained due to conflict." (`2010-07-06_minutes_Minutes_597f66.pdf` p.4) |
| 2010-12-21 | RES 285-10 | Award Contract/ Non-Fair & Open/Support & Maintenance Township Website/C3 Holdings, LLC/155 Franklin Avenue,… | COCCHIOLA | ABSTAIN | "Commissioner Evans, when we first utilized the services of I had a conflict. This is many years ago. I no longer have that conflict, but I think I'm just for safety's j ust to be sure, I'm just going to abstain from the vote" (`2010-12-21_minutes_Minutes_1bcca5.pdf` p.37) |
| 2010-12-30 | RES 308-10 | Award Non-Fair & Open Contract/Municipal Tax Counsel/Piro, Zinna, Cifelli, Paris & Genitempo | COCCHIOLA | ABSTAIN | "I'll abstain, due to conflict. Mr. Cifelli represents my husband, and Commissioner Evans, I'11 ask you to execute that contract?" (`2010-12-30_minutes_Minutes_208d52.pdf` p.17); earlier at the meeting: "I'm going to abstain from that, because Mr. Cifelli 4 represents my husband." (`2010-12-30_minutes_Minutes_208d52.pdf` p.4); typed on the form: "ABSTAINED DUE TO CONFLIECT" (`2010-12-30_minutes_Minutes_208d52.pdf` p.62) |
| 2011-02-15 | COMMUNICATIONS | correspondence . MADAM CLERK: We also have a few items . The first one is from the Franklin Steakhouse . The… | COCCHIOLA | ABSTAIN | "Abstain for conflict." (`2011-02-15_minutes_Minutes_d0704a.pdf` p.13) |
| 2011-10-04 | ORD 3178 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED VEHI… | SCARPELLI | ABSTAIN | "I'm going to abstain as Mr. Scaperada is a relative of mine . He's an objector . But for the record, if I didn't have a conflict, I'd be voting in favor of this ." (`2011-10-04_minutes_Minutes_a883a2.pdf` p.39) |
| 2011-10-18 | RES 218-11 | Authorize Change Order No. 1/Angelo Cifelli, Jr., Esq., 360 Passaic Avenue, Nutley, NJ 07110/$10,000.00 | COCCHIOLA | ABSTAIN | typed on the form: "(Due to Conflict)" (`2011-10-18_minutes_Minutes_0397e9.pdf` p.69) |
| 2012-01-03 | RES 2-12 | Award Non-Fair & Open Contract/Municipal Tax Counsel/Tax Appeals/Law Firm of Piro, Zinna, Cifelli, Paris & Ge… | COCCHIOLA | ABSTAIN | the minutes: "Commissioner Tucci & Mayor Cocchiola Abstained due to conflict." (`2012-01-03_minutes_Minutes_e80569.pdf` p.3) |
| 2012-01-03 | RES 2-12 | Award Non-Fair & Open Contract/Municipal Tax Counsel/Tax Appeals/Law Firm of Piro, Zinna, Cifelli, Paris & Ge… | TUCCI | ABSTAIN | the minutes: "Commissioner Tucci & Mayor Cocchiola Abstained due to conflict." (`2012-01-03_minutes_Minutes_e80569.pdf` p.3) |
| 2012-01-17 | RES 21-12 | Fill Vacancy Office of the Mayor/Effective January 31, 2012 | EVANS | NAY | earlier at the meeting: "… We should approach the mayoral election process on this basis, free of distraction. I'm confident that Nutley will continue its long history of electing great commissioners and mayors. In May, if I am reelected, I will gladly continue to support my commissioners and the Office of Mayor. With that said, I cannot support filling the seat of Mayor before the upcoming election by any of us, and that goes for me, too.…" (`2012-01-17_minutes_Minutes_5f3800.pdf` p.14) |
| 2012-09-18 | MINUTES | minutes this evening, Mayor. MAYOR PETRACCO: Thank you. Move it. UNIDENTIFIED MALE SPEAKER: Second. | ROGERS | ABSTAIN | "I abstain on the 17th of April, the 1st of May -- I wasn't here." (`2012-09-18_minutes_Minutes_25af1c.pdf` p.3) |
| 2012-11-20 | ORD 3223 | "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHME… | ROGERS | NAY | earlier at the meeting: "… I don't know. I don't know if this will save taxpayer dollars. I haven't seen it. I'll leave that the money and the financial end of it to the experts on this Board. I am an expert in law enforcement so I feel I'm qualified to make some judgments and if I'm to make a prudent decision on this ordinance, it'd be in the best interest of the people. I believe that before I can ever support an ordinance such as this --…" (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.7) |
| 2012-11-20 | ORD 3223 | "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHME… | TUCCI | NAY | "Okay. I am not currently in a position to vote yes on this ordinance because I have not seen an overall plan in relation to the police department. We have had some conversations talking about different concepts. We have a chief that's retiring in the next 10 or 11 months. I -- and I also approach this from a different perspective but let me add or delete positions in a TO where there are lists pending. I believe the…" (`2012-11-20_minutes_Minutes_b8d3fb.pdf` p.12) |
| 2013-07-16 | MINUTES | minutes this evening. They're all for the year 2013; January 4th, January 15th, February 5th, February 19th,… | SCARPELLI | ABSTAIN | Mayor Petracco to the member: "You need to vote abstain. Members (indiscernible) ones were just -- we'll put that on the record." (`2013-07-16_minutes_Minutes_ce3d6d.pdf` p.3) |
| 2013-10-01 | RES 239-13 | Nutley PBA Local# 33/Memorandum of Understanding/4 Year Contract | ROGERS | ABSTAIN | "As mandated by State statute, I'll have to abstain to avoid a conflict of interest." (`2013-10-01_minutes_Minutes_771bcb.pdf` p.29) |
| 2014-03-04 | COMMUNICATIONS | communication from Enterprise Rent-A-car from Mr. Michael Copp (ph). Mr. Copp, on behalf of Enterprise Rent-A… | EVANS | ABSTAIN | "I abstain. I'm a member." (`2014-03-04_minutes_Minutes_9d4061.pdf` p.5) |
| 2014-05-20 | RES 119-14 | Merchant Services/LINK2GOV CORP/FIS, 601 Riverside Avenue, Jacksonville, Florida 32204 | PETRACCO | ABSTAIN | "I'm going to abstain because I use this at my two businesses that I have. I do business with them so I" (`2014-05-20_minutes_Minutes_932f91.pdf` p.30) |
| 2014-07-15 | RES 172-14 | BE IT RESOLVED, by the Board of Comn1issioners, Township ofNutley that PashmanStein, 21 Main Street, Suite 10… | TUCCI | ABSTAIN | "I don't believe I have a conflict, but I'm going to abstain." (`2014-07-15_minutes_Minutes_5278f4.pdf` p.100) |
| 2014-08-05 | RES 178-14 | Award Non-Fair & Open Contract/Hatch Mott MacDonald, 111 Wood Avenue, South Iselin, NJ 08830-4112/Professiona… | EVANS | ABSTAIN | "I abstain with a potential conflict." (`2014-08-05_minutes_Minutes_dc8469.pdf` p.110) |
| 2014-09-02 | ORD 3298 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE TOWNSHIP OF NUTLEY CODE, CHAPTER 49, ENTITLED ESTABLISHMEN… | ROGERS | ABSTAIN | "I abstain on the advice of counsel." (`2014-09-02_minutes_Minutes_b9d318.pdf` p.10) |
| 2014-10-07 | MINUTES | Motion to approve the minutes of the meeting of August 19, 2014 | PETRACCO | ABSTAIN | Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just did with 2005, we're going to go forward with the rest. Just understand which ones you can vote on and which ones you need to abstain for. Thank you." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41) |
| 2014-10-07 | MINUTES | Motion to approve the minutes of the meeting of August 19, 2014 | ROGERS | ABSTAIN | Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just did with 2005, we're going to go forward with the rest. Just understand which ones you can vote on and which ones you need to abstain for. Thank you." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41) |
| 2014-10-07 | MINUTES | Motion to approve the minutes of the meeting of August 19, 2014 | SCARPELLI | ABSTAIN | Mr. Genitempo to the member: "Commissioner, you have to abstain on all of them." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41); Mr. Genitempo to the member: "… Ms. Pettas did a great job of summarizing these and putting them together and understanding which ones you're allowed to vote on and which ones you're not. A simple majority of those not abstaining is enough to carry approval of the minutes. So, as we just did with 2005, we're going to go forward with the rest. Just understand which ones you can vote on and which ones you need to abstain for. Thank you." (`2014-10-07_minutes_Minutes_3abe51.pdf` p.41) |
| 2015-03-03 | RES 66-15 | Award Contract for Insurance Accident and Safety Review/C. Walter Searle Insurance Agency LLC, 410 Franklin A… | PETRACCO | ABSTAIN | "I abstain. I do some business with Searle Insurance." (`2015-03-03_minutes_Minutes_678cc1.pdf` p.8) |
| 2015-09-15 | MINUTES | minutes for August 18, 2015. I need a motion. COMMISSIONER SCARPELLI: Move. COMMISSIONER ROGERS: Second. | PETRACCO | ABSTAIN | "I was absent so I'll abstain also." (`2015-09-15_minutes_Minutes_f09438.pdf` p.3) |
| 2015-11-23 | RES 335-15 | Authorize One-Year Extension for Contract for Insurance Accident and Safety Review Board Meetings/C. Walter S… | PETRACCO | ABSTAIN | "I will abstain. I do some business with Searle." (`2015-11-23_minutes_Minutes_4ac7be.pdf` p.77) |
| 2016-11-01 | MINUTES | minutes for September 20th, 2016 and October 4th, 2016. COMMISSIONER TUCCI: Move it. COMMISSIONER EVANS: Seco… | ROGERS | ABSTAIN | Madam Clerk to the member: "You just need to abstain." (`2016-11-01_minutes_Minutes_e30204.pdf` p.29) |
| 2017-03-13 | RES 69-17 | WHEREAS, the PBA Local 33 and PBA Local 33 (Superiors) ( collectively referred to as "PBA") filed an Unfair P… | ROGERS | ABSTAIN | "… It's changing because men and women like you have maintained your integrity, still enforce the law. You still went out and you did your job. Especially in Nutley, we're very proud to say we still have the finest police department if not in the state, in the country. I have been advised by counsel, and counsel you could step in if you want, who has done extensive research on whether I can participate in this vote.…" (`2017-03-07_minutes_Minutes_6a3fa8.pdf` p.9) |
| 2017-07-05 | RES 149-17 | Amending Agreement with Northwest Essex Community Healthcare Network, Inc., 570 Belleville Avenue, Belleville… | SCARPELLI | ABSTAIN | "I'm also going to abstain. I don't know if I have a conflict but I'm going to be on the safe side." (`2017-07-05_minutes_Minutes_01b5b5.pdf` p.36) |
| 2017-10-03 | HEARING ORD 3365 | Hearing on: AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COU… | ROGERS | ABSTAIN | "Abstain on advice on counsel." (`2017-10-03_minutes_Minutes_634040.pdf` p.46) |
| 2017-10-03 | ORD 3364 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX… | ROGERS | ABSTAIN | "Counsel has completed some extensive research on to whether I can vote on the contract or not. His decision has been that I will have to recuse myself due to a conflict of interest and he gives this advance to protect us all, both the Township and the integrity of the contract. I cannot even comment on the contract. But what I can do is comment on you, on the police department and on the safety of the community. So,…" (`2017-10-03_minutes_Minutes_634040.pdf` p.40) |
| 2017-12-05 | RES 267-17 | OneYear Extension / C. Walter Searle Contract / Accident Safety Review and Consulting | PETRACCO | ABSTAIN | "I have to abstain, only because I do business with Bobby Searle." (`2017-12-05_minutes_Minutes_b40fd2.pdf` p.20) |
| 2018-09-18 | ORD 3398 | ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 96, ENTITLED "LENGTH… | EVANS | NAY | earlier at the meeting: "I have people in my department who attend training, as relevant to their jobs, and I have paid for that training as a commissioner, because it's relevant to their job, as all commissioners have done. I have made the determination to do this in a very thorough and comprehensive way. I do not understand why it was voted down, but I appreciate the perspective, and, most respectfully, I disagree, but that's for another…" (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.18); earlier at the meeting: "Yeah -- I don't have it in front of me, the full timing, but it could be part -- some of it could be part of the day. Some of it could be a full day. But, yes, it's in a curricula structure. The title of the course I disagree with, because it's open. It's also been a course that's been recommended by the New Jersey Municipal Clerks' Association. Many clerks have attended this program." (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.18) |
| 2019-02-19 | ORD 3411 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO UR… | EVANS | NAY | earlier at the meeting: "Procedurally --" (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39); earlier at the meeting: "It's just a procedural requirement." (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39) |
| 2019-02-19 | ORD 3411 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO UR… | TUCCI | NAY | earlier at the meeting: "Because we've reintroduced --" (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.39) |
| 2019-02-19 | ORD 3412 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO UR… | ROGERS | NAY | "Procedures." (`2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41) |
| 2020-03-17 | MINUTES | minutes for February 18th, 2020. We need a motion. COMMISSIONER PETRACCO: Move it. COMMISSIONER TUCCI: Second. | ROGERS | ABSTAIN | "Will I abstain on that one? Was that the meeting that I missed, I believe?" (`2020-03-17_minutes_Minutes_889581.pdf` p.5) |
| 2020-09-15 | RES 203-20 | to Adopt the 2020 Municipal Budget as amended (Resolution No. 84-20 introduced May 5, 2020 & Public Hearing J… | KELLY | ABSTAIN | "Just before I vote, I want to explain my vote. I'm abstaining, and I'm abstaining simply for the reason that the budget was developed and introduced prior to me taking office. So I abstain." (`2020-09-15_minutes_Minutes_385239.pdf` p.15) |
| 2025-12-16 | RES 378-25 | Changer Order No. 2 / Inglesino Taylor, LLC / OPRA-OPMA matters, compliance, procedural and general legal iss… | TUCCI | ABSTAIN | Deputy Mayor Evans to the member: "Excuse me, no. You have to abstain to that --" (`2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf` p.32) |



### Votes against one item of a list

On these roll calls a member voted for a list and against one item on it. The ledger counts the vote on the list (AYE), so they are not in the table above.

| Date | Measure | Member | What the member said | Source |
|---|---|---|---|---|
| 2013-03-05 | BILLS | ROGERS | "Yes, on all but Purchase Order 1300. I vote no on that." | `2013-03-05_minutes_Minutes_8169d6.pdf` p.4 |
| 2017-06-20 | RES 140-17 | ROGERS | "No --yes on all except the Huddle is a "no"." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.45 |
| 2017-06-20 | RES 140-17 | TUCCI | "Yes on all except Huddle which I'll vote "no" as long as it's legal." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.45 |
| 2017-06-20 | RES 140-17 | EVANS | "I'll vote "yes" on all and I'll vote "no" on the Huddle with qualification that we review the ordinance and I agree with Commissioner Tucci as long as we're legally allowed to do that." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.46 |
| 2017-06-20 | RES 140-17 | PETRACCO | "I will follow suit again. I'll vote "no" -- I vote "yes" on all of them except for the Huddle, again, as quoted by Commissioner Evans, as long as it's legal to do that." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.46 |
| 2017-06-20 | RES 140-17 | SCARPELLI | "I'm going to vote the same way, Madam Clerk and I offer to have a meeting with the Huddle to see if we can resolve some of the issues." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.46 |
| 2018-09-18 | BILLS | ROGERS | "I'm voting aye, with the exception of 18-01934. I vote no at this time." | `2018-09-18_minutes_Minutes_e50ccc.pdf` p.13 |
| 2018-09-18 | BILLS | TUCCI | "I vote yes, with the exception of Item 18-01934, which I'm voting no on, because I do not believe it's a proper expenditure of taxpayer money and it's outside the scope of the individual who would be attending this course." | `2018-09-18_minutes_Minutes_e50ccc.pdf` p.13 |
| 2018-09-18 | BILLS | PETRACCO | "I vote no -- I vote aye, except for 18-01934." | `2018-09-18_minutes_Minutes_e50ccc.pdf` p.14 |


- **June 20, 2017, one bar's liquor licence.** The other licences were renewed by Resolution 140-17. The Board renewed this one six days later by Resolution 148-17, AYE 5 (`2017-06-26_minutes_Minutes_3d292c.pdf` p.32): "Huddle Sports Bar & Grill, 350 Passaic Avenue, plenary retail consumption license. I move the Resolution." (`2017-06-26_minutes_Minutes_3d292c.pdf` p.32).
- **September 18, 2018, a $2,500.00 course at Rutgers (P.O. 18-01934).** Three members refused the item, so it was not paid: "COMMISSIONER EVANS: It's not for anything. It was voted down by the board." (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.15). Commissioner Evans had put it forward: "COMMISSIONER EVANS: The training was for management development courses, all right, for a person to attend those courses, which was consistent with their job responsibilities and their duties, as determined by me that were valid and necessary for them to do." (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.16). Commissioner Tucci: "it's a worthwhile class, but I do not believe it should be done on township time and paid for with township money, and I say that respectfully." (`2018-09-18_minutes_Minutes_e50ccc.pdf` p.17).


### Answers changed during a roll call

A member who answered and then, queried by the clerk or catching the slip, answered differently is recorded with the second answer (*corrected*). When the Board took a roll call again (*revote*), the revote is the vote and the first answers are shown here, word for word. Neither kind is counted twice.

| Date | Measure | Member | Kind | What was said | Source |
|---|---|---|---|---|---|
| 2014-06-17 | RES 153-14 | ROGERS | first roll call, retaken | "AYE: Aye." | `2014-06-17_minutes_Minutes_16998f.pdf` p.25 |
| 2014-06-17 | RES 153-14 | SCARPELLI | first roll call, retaken | "AYE: Aye. �-- - -----·----·----.. ··--·---------------------------�" | `2014-06-17_minutes_Minutes_16998f.pdf` p.25 |
| 2014-10-07 | MINUTES | EVANS | corrected | "Aye. … Excuse me . I'm absent/excused." | `2014-10-07_minutes_Minutes_3abe51.pdf` p.49 |
| 2014-10-07 | MINUTES | PETRACCO | corrected | "I vote yes for all of them, except for -- I have to abstain on -- … Okay. I will abstain." | `2014-10-07_minutes_Minutes_3abe51.pdf` p.41 |
| 2016-11-01 | MINUTES | ROGERS | corrected | "Aye. … Okay. Abstain. I'm sorry. Thank you." | `2016-11-01_minutes_Minutes_e30204.pdf` p.29 |
| 2017-04-04 | RES 92-17 | EVANS | first roll call, retaken | "ABSENT: (not called)" | `2017-04-04_minutes_Minutes_eca623.pdf` p.54 |
| 2017-04-04 | RES 92-17 | PETRACCO | first roll call, retaken | "AYE: Aye." | `2017-04-04_minutes_Minutes_eca623.pdf` p.55 |
| 2017-04-04 | RES 92-17 | ROGERS | first roll call, retaken | "AYE: Aye." | `2017-04-04_minutes_Minutes_eca623.pdf` p.54 |
| 2017-04-04 | RES 92-17 | SCARPELLI | first roll call, retaken | "AYE: Aye." | `2017-04-04_minutes_Minutes_eca623.pdf` p.55 |
| 2017-04-04 | RES 92-17 | TUCCI | first roll call, retaken | "AYE: Aye." | `2017-04-04_minutes_Minutes_eca623.pdf` p.55 |
| 2017-06-20 | RES 140-17 | EVANS | first roll call, retaken | "AYE: I'll vote on the ordinance but I will qualify my vote on the fact that we have to review the ordinance as we suggested and make sure i…" | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.43 |
| 2017-06-20 | RES 140-17 | PETRACCO | first roll call, retaken | "AYE: I will follow suit with the Board and abstain from voting on the Huddle Inn and vote "yes" for the rest of the ordinance." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.44 |
| 2017-06-20 | RES 140-17 | ROGERS | first roll call, retaken | "AYE: I'm voting on all but the Huddle Sports Bar, which I will vote "no"." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.43 |
| 2017-06-20 | RES 140-17 | SCARPELLI | first roll call, retaken | "AYE: I'll vote the same way, Madam Clerk." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.44 |
| 2017-06-20 | RES 140-17 | TUCCI | first roll call, retaken | "AYE: I will also vote on everything but the Huddle Sports Bar, if that's legal. I'll abstain on that one." | `2017-06-20_minutes_Minutes_ba32e9.pdf` p.43 |
| 2019-02-19 | ORD 3411 | ROGERS | corrected | "Aye. … No." | `2019-02-19_minutes_Minutes_cfc2ee.pdf` p.38 |
| 2019-02-19 | ORD 3412 | ROGERS | corrected | "Aye. … No, no. All right. I'm mixed up guys, sorry." | `2019-02-19_minutes_Minutes_cfc2ee.pdf` p.41 |
| 2020-12-01 | RES 290-20 | TUCCI | corrected | "Aye. Oh, I'm sorry. I abstain." | `2020-12-01_minutes_Minutes_9e328d.pdf` p.23 |
| 2023-07-06 | ORD 3515 | KELLY | first roll call, retaken | "AYE: Aye." | `2023-07-06_minutes_BOC_Minutes_-_7-6-23_81eb37.pdf` p.14 |


## 5. Ordinances

Ordinance numbers in the record: **553** (all of them, with titles, dates, sponsors, roll calls and files, are in `reports/ordinances.csv`). Bond ordinances: **36**.

| Status in the online record | Ordinances |
|---|---|
| adopted: roll call recorded | 472 |
| introduction only in the online record | 34 |
| posted as an adoption copy; no roll call online | 23 |
| posted as an adoption copy that repeats the introduction file; no roll call online | 3 |
| adoption roll call recorded with fewer than the required AYE votes (see tally) | 2 |
| introduction voted down on its recorded roll call (see tally) | 1 |
| adopted on 2013-05-16 by the Clerk's notice (AYE 4, ABSENT 1): `2013-05-16_minutes_Minutes_99313a.pdf` p.38 | 1 |
| adoption roll call only partly captured; the outcome is not stated in the ledger | 1 |
| adopted on 2022-12-06 by the Clerk's notice (AYE 4, ABSENT 1): `undated_public_notice_2022_Public_Notices_Ordinance_3503_2022_PETRACCO_ORD_ADOPT_3503_Amend_handicap_p_c376ed.pdf` p.1 | 1 |
| adopted on 2022-12-06 by the Clerk's notice (AYE 4, ABSENT 1): `undated_public_notice_2022_Public_Notices_Ordinance_3504_2022_PETRACCO_ORD_ADOPT_3504_Amend_handicap_p_3b7cb9.pdf` p.1 | 1 |
| adopted on 2024-09-17 by the Clerk's notice (AYE 4, ABSENT 1): `undated_public_notice_2024_Public_Notices_2024_ORD_ADOPT_3561_Non-Union_Salary_Ordinance_b5f2ce.pdf` p.1 | 1 |
| adopted on 2025-03-18 by the Clerk's notice (AYE 5): `undated_public_notice_2025_Public_Notices_2025_EVANS-BOC_ORD_ADOPT_3579_ACQUISITION_OF_EQUIPMENT_d51abb.pdf` p.1 | 1 |
| adopted on 2025-08-19 by the Clerk's notice (AYE 3, ABSTAIN 1, ABSENT 1): `undated_public_notice_2025_Public_Notices_O_2025_ORD_ADOPT_3597_FIX_SALARIES_NON-UNION_504c33.pdf` p.1 | 1 |
| adopted on 2026-04-07 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3608_Adoption_Ordinance-3608-Adoption_2d1155.pdf` p.1 | 1 |
| adopted on 2026-08-18 by the Clerk's notice (AYE 3, ABSENT 2): `undated_public_notice_Public_Notices_Ordinance_3620_Adoption_6d4f26.pdf` p.1 | 1 |
| adopted on 2026-08-18 by the Clerk's notice (AYE 3, ABSENT 2): `undated_public_notice_Public_Notices_Ordinance_3622_Adoption_ac1c59.pdf` p.1 | 1 |
| adopted on 2026-08-18 by the Clerk's notice (AYE 3, ABSENT 2): `undated_public_notice_Public_Notices_Ordinance_3623_Adoption_5e9893.pdf` p.1 | 1 |
| adopted on 2026-09-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3624_Adoption_838284.pdf` p.1 | 1 |
| adopted on 2026-09-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3625_Adoption_50ba58.pdf` p.1 | 1 |
| adopted on 2026-12-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3627_Adoption_Ord_3627_Adopt_53fa5e.pdf` p.1 | 1 |
| adopted on 2026-12-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3628_Adoption_Ord_3628_Adopt_eaeccd.pdf` p.1 | 1 |
| adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3629_Adoption_54d3e4.pdf` p.6 | 1 |
| adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3632_Adoption_b8ca94.pdf` p.1 | 1 |
| adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3633_Adoption_72466c.pdf` p.1 | 1 |


Where no minutes or signed form of the vote is online but the Clerk's notice of final adoption prints the roll call, the status gives the notice's tally, and those votes are in the ledger marked `legal_notice`. An *adoption copy* is the file the Township posts under the adoption meeting. **36** adoption copies repeat the introduction copy word for word, so the copy alone does not show that the ordinance passed; a roll call does. Bond ordinances need 4 of 5 votes (N.J.S.A. 40A:2-17(b), section 10); others need a majority.


For 2010–2015, before the Township posted ordinance files, **133** ordinances (Nos. 3136–3335) take their sponsor, dates and title from the full text printed in the minutes (`ordinance_headers.file_kind = 'minutes'`). A hearing date printed there is the one scheduled, unless the copy also says ADOPTED.


### Ordinances the minutes print as pulled or not introduced

The clerk printed each in full with its planned dates, marked as not introduced that night; those dates are not entered as an introduction. Where the minutes also record a roll call on the introduction that night, the last column gives it: *not introduced* then means the motion failed.

| No. | Words printed | Source | Roll call on the introduction that night |
|---|---|---|---|
| 3223 | "NOT INTRODUCED AT THIS MEETING (TUESDAY, OCTOBER 16, 2012) Ordinance No. 3223" | `2012-10-16_minutes_Minutes_7855a3.pdf` p.60 | none recorded |
| 3223 | "NOT INTRODUCED Ordinance No. 3223" | `2012-11-20_minutes_Minutes_b8d3fb.pdf` p.44 | 2–3 (aye: Petracco, Scarpelli; nay: Evans, Rogers, Tucci), p.9 |
| 3227 | "NOT INTRODUCED AT THIS MEETING, ORDINANCE DEFERRED TO THE NEXT MEETING SCHEDULED FOR TUESDAY, FEBRUARY 5, 201 3. Ordinance No. 3227" | `2013-01-15_minutes_Minutes_bcdaae.pdf` p.53 | none recorded |
| 3239 | "PULLED NOT INTRODUCED AT THIS ( MEETING TUESDAY, MAY 7, 2013) Ordinance No. 3239" | `2013-05-07_minutes_Minutes_1a1d7f.pdf` p.45 | none recorded |
| 3244 | "PULLED NOT INTRODUCED ( Ordinance No. 3244" | `2013-06-18_minutes_Minutes_edd961.pdf` p.86 | none recorded |


### Ordinances introduced or scheduled on or after 2026-11-05

| No. | Title | Introduced | By | Hearing (intro copy) | Adoption evidence | Status |
|---|---|---|---|---|---|---|
| 3627 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEH… | 2026-11-05 | COMMISSIONER ALPHONSE PETRACCO | 2026-12-01 | 2026-12-01 AYE 5 NAY 0 ABST 0 ABS 0 [legal_notice] undated_public_notice_Public_Notices_O… | adopted on 2026-12-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3627_Adoption_Ord_3627_Adopt_53fa5e.pdf` p.1 |
| 3628 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEH… | 2026-11-05 | COMMISSIONER ALPHONSE PETRACCO | 2026-12-01 | 2026-12-01 AYE 5 NAY 0 ABST 0 ABS 0 [legal_notice] undated_public_notice_Public_Notices_O… | adopted on 2026-12-01 by the Clerk's notice (AYE 5): `undated_public_notice_Public_Notices_Ordinance_3628_Adoption_Ord_3628_Adopt_eaeccd.pdf` p.1 |
| 3629 | AN ORDINANCE AMENDING ORDINANCE NO. 3620, ESTABLISHING THE SALARIES OF NON- UNION EMPLOYEES OF THE TOWNSHIP O… | 2026-11-05; 2026-12-01 | MAYOR JOHN V. KELLY, III, ALONG WITH TH… | 2026-12-01; 2026-12-15 | 2026-12-15 AYE 5 NAY 0 ABST 0 ABS 0 [legal_notice] undated_public_notice_Public_Notices_O… | adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3629_Adoption_54d3e4.pdf` p.6 |
| 3630 | ORDINANCE AMENDING AN APPROPRIATION ORDINANCE OF THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, NEW JERSEY,… | 2026-11-23 | COMMISSIONER THOMS J. EVANS | 2026-12-03 | 2026-12-03 | posted as an adoption copy that repeats the introduction file; no roll call online |
| 3631 | ORDINANCE AMENDING AN APPROPRIATION ORDINANCE OF THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, NEW JERSEY,… | 2026-11-23 | COMMISSIONER THOMS J. EVANS | 2026-12-03 | 2026-12-03 | posted as an adoption copy that repeats the introduction file; no roll call online |
| 3632 | ORDINANCE PROVIDING FOR FRANKLIN AVENUE SIDEWALK IMPROVEMENTS, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNT… | 2026-12-01 | COMMISSIONER THOMAS J. EVANS AND COMMIS… | 2026-12-15 | 2026-12-15 AYE 5 NAY 0 ABST 0 ABS 0 [legal_notice] undated_public_notice_Public_Notices_O… | adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3632_Adoption_b8ca94.pdf` p.1 |
| 3633 | ORDINANCE PROVIDING FOR INFRASTRUCTURE IMPROVEMENTS AT FATHER GLOTZBACH PARK , IN AND BY THE TOWNSHIP OF NUTL… | 2026-12-01 | COMMISSIONER THOMAS J. EVANS / COMMISSI… | 2026-12-15 | 2026-12-15 AYE 5 NAY 0 ABST 0 ABS 0 [legal_notice] undated_public_notice_Public_Notices_O… | adopted on 2026-12-15 by the adopted copy the Clerk posted as its notice (AYE 5; its certification is unsigned): `undated_public_notice_Public_Notices_Ordinance_3633_Adoption_72466c.pdf` p.1 |
| 3634 | AN ORDINANCE TO AMEND CHAPTER 685 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "WATER" AND, MORE SPECIFICA… | 2026-12-01 | COMMISSIONER JOSEPH P. SCARPELLI AND | 2026-12-15 |  | introduction only in the online record |
| 3635 | AN ORDINANCE TO AMEND CHAPTER 585 OF THE CODE OF THE TOWNHISP OF NUTLEY, ENTITLED "SEWER" AND, MORE SPECIFICA… | 2026-12-01 | COMMISSIONER JOSEPH P. SCARPELLI AND | 2026-12-15 |  | introduction only in the online record |


## 6. Money, contracts and interests: what the record shows

This section lists documented facts that bear on incentives: the members' own pay, contracts awarded without public bidding, tax agreements with developers, and what the Board discusses in closed session. Campaign contributions come from the ELEC files the user supplied, not from Township records (6.8).

### 6.1 The commissioners' own pay (salary ordinances)

N.J.S.A. 40:73-6: "The salary or compensation of all officers and employees of the municipality shall be fixed by the board of commissioners". The salary ordinances list the members' own posts:

| Ordinance | Adoption copy date | Lines for the members' own posts (min = max) | File |
|---|---|---|---|
| ORD 3342 | 2016-10-18 | Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Mayor and Director of Public Works $2,700.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2016-10-18_ordinance_Ord_3342_Adopt_44e1c2.pdf` |
| ORD 3385 | 2018-06-19 | Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Mayor and Director of Public Works $2,700.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2018-06-19_ordinance_Ord_3385_Adopt_bc7fc8.pdf` |
| ORD 3431 | 2020-01-02 | Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Mayor and Director of Public Works $2,700.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2020-01-02_ordinance_Ord_3431_Adopt_9f13ae.pdf` |
| ORD 3468 | 2021-04-06 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Director of Public Works $2,250.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2021-04-06_ordinance_BOC_Ord_3468_Adopt_b33377.pdf` |
| ORD 3485 | 2022-02-01 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Director of Public Works $2,250.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2022-02-01_ordinance_BOC_Ord_3485_Adopt_edf55e.pdf` |
| ORD 3505 | 2023-01-03 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.2); Director of Public Safety $2,250.00 (p.3); Director of Public Works $2,250.00 (p.4); Director of Parks & Public Property $2,250.00 (p.5) | `2023-01-03_ordinance_BOC_Ord_3505_Adopt_d7f613.pdf` |
| ORD 3526 | 2023-09-05 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.3); Director of Public Safety $2,250.00 (p.4); Director of Public Works $2,250.00 (p.5); Director of Parks & Public Property $2,250.00 (p.6) | `2023-09-05_ordinance_BOC_Ord_3526_Adopt_2268f0.pdf` |
| ORD 3561 | 2024-09-17 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.2); Director of Public Safety $2,250.00 (p.3); Director of Public Works $2,250.00 (p.4); Director of Parks & Public Property $2,250.00 (p.5) | `2024-09-17_ordinance_BOC_Ord_3561_Adopt_f853fa.pdf` |
| ORD 3597 | 2025-08-19 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.2); Director of Public Safety $2,250.00 (p.3); Director of Public Works $2,250.00 (p.4); Director of Parks & Public Property $2,250.00 (p.5) | `2025-08-19_ordinance_BOC_Ord_3597_-_Adopt_8c543a.pdf` |
| ORD 3620 | 2026-08-18 | Mayor $450.00 (p.1); Director of Public Affairs $2,250.00 (p.2); Director of Revenue and Finance $2,250.00 (p.2); Director of Public Safety $2,250.00 (p.3); Director of Public Works $2,250.00 (p.4); Director of Parks & Public Property $2,250.00 (p.5) | `2026-08-18_ordinance_BOC_Ord_3620_-_Adopt_5697ec.pdf` |


The column headings in these ordinances are "BASE SALARY MINIMUM" and "BASE SALARY MAXIMUM"; the ordinances quoted do not state a pay period for these lines.


### 6.2 Contracts awarded without public bidding ("non-fair and open")

Agenda items describing a non-fair-and-open award: **144** (2009-07-21 to 2026-10-20); all are in `reports/non_fair_and_open_contracts.csv` with the vote on each. N.J.S.A. 19:44A-20.5 (section 10) bars such a contract above $17,500 with a business that made a reportable contribution to a sitting member's candidate committee in the preceding year. Vendors named most often:

| Vendor (as written on the agenda) | Awards | Years | Sum of amounts stated on the agenda | Latest item |
|---|---|---|---|---|
| dmr architects | 7 | 2020–2022 | $75,000 | 2022-03-15 RES 94-22: Authorize award of non-fair and non-open contract to DMR Architects, P.C. of 777 Terrace… |
| inglesino | 7 | 2018–2022 | $185,000 | 2022-11-14 RES 321-22: Authorize and approve a non-fair and open contract to Inglesino, Webster, Wyciskala & Tay… |
| millennium strategies | 5 | 2020–2026 | $185,200 | 2026-01-20 RES 8-26: Award of a non-fair and open contract to Millennium Strategies, LLC / Grant Consulting Se… |
| thomas greco publishing | 5 | 2021–2026 | $262,000 | 2026-10-20 RES 284-26: Award of non-fair and open contract to Thomas Greco Publishing, Inc. / Local Public Relat… |
| dassahaines architectural group | 4 | 2021–2026 | $62,650 | 2026-09-15 RES 245-26: Award of non-fair and open contract to Dassa-Haines Architectural Group LLC. / Renovation… |
| gtbm | 4 | 2023–2026 | $180,000 | 2026-04-21 RES 97-26: Award of non-fair and open Contract to GTBM, Inc for Municipal Court E-Ticket Program/ Ja… |
| gtbm infocom eticketing system | 4 | 2015–2019 | $180,000 | 2019-11-18 RES 299-19: Authorize Non-Fair and Open Contract with GTBM Inc. Info-Com E-Ticketing System/Term of C… |
| pennoni associates | 4 | 2022–2026 | $580,000 | 2026-04-21 RES 95-26: Amended award of non-fair and open Contract to Pennoni Associates, Inc. for Engineering C… |
| angelo cifelli | 3 | 2020–2021 | $72,000 | 2021-04-06 RES 73-21: Award of non-fair and open contract to Angelo Cifelli, Jr. Esq., of the Law Firm of Piro,… |
| gaccione & pomaco | 3 | 2023–2025 | $22,500 | 2025-12-16 RES 358-25: Award of non-fair and non-open contract to the Law Firm of Gaccione & Pomaco, P.C. / Outs… |
| hoplite communications | 2 | 2023–2023 | $14,000 | 2023-02-07 RES 35-23: Award of non-fair and open contract to HOPLITE COMMUNICATIONS, LLC, with offices located… |
| inglesino of the webster | 2 | 2021–2022 | $170,000 | 2022-11-14 RES 322-22: Award of non-fair and non-open contract with the Law Firm of Inglesino of the Webster, Wy… |
| ramon e rivera | 2 | 2022–2023 | $150,000 | 2023-12-05 RES 305-23: Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/ Antonelli… |
| viridian environmental consultants | 2 | 2023–2023 | $47,700 | 2023-07-06 RES 156-23: Award of Non-Fair and Open contract to Viridian Environmental Consultants, P.O. box 3009,… |
| banker group | 1 | 2023–2023 | $25,000 | 2023-02-07 RES 51-23: Award of non-fair and open contract to The Banker Group / Specialized financial impact an… |
| dassa haines architectural group | 1 | 2016–2016 | $8,750 | 2016-03-15 RES 72-16: Award of Non-Fair and Open Contract to Dassa Haines Architectural Group, LLC, 16 Portland… |
| hbc | 1 | 2017–2017 | $25,400 | 2017-12-29 RES 311-17: Authorize to enter into Non-Fair and Open Contract with HBC Company Inc. / Installation o… |
| john p inglesino | 1 | 2021–2021 | $50,000 | 2021-10-19 RES 276-21: Approve the award of a professional services contract to John P. Inglesino, Esq., of the… |
| john p inglesino of lnglesino | 1 | 2021–2021 | $75,000 | 2021-04-06 RES 74-21: Award of non-fair and open contract to John P. Inglesino of lnglesino, Webster, Wyciskala… |
| mott macdonald | 1 | 2018–2018 | $15,000 | 2018-06-07 RES 138-18: Award of non-fair and open contract to Mott MacDonald / Professional Engineering Services… |
| neglia engineering associates | 1 | 2022–2022 | $37,400 | 2022-03-15 RES 78-22: Award of non-fair and open contract to Neglia Engineering Associates for Project Coordina… |
| paul ricci | 1 | 2023–2023 | $3,000 | 2023-04-18 RES 101-23: Award of non-fair and Open Contract to Paul Ricci, AICP, P.P., of Ricci Planning ("Ricci… |
| scarinci and hollenbeck | 1 | 2017–2017 | $75,000 | 2017-03-07 RES 64-17: Pursuant to the Provisions of N.J.S.A. 19:44A-20.4 or 20.5 /Award of Non-Fair and Open Co… |
| topology | 1 | 2021–2021 | $0 | 2021-11-04 RES 293-21: Award of non-fair and open contract to TOPOLOGY, L.L.C., 60 Union Street, #l-N, Newark, N… |
| zimmerer | 1 | 2021–2021 | $0 | 2021-11-04 RES 287-21: Award of non-fair and open contract to Zimmerer, Murray, Conyngham and Kunzier, Park 80 W… |


Amounts are the figures printed in agenda descriptions (usually "not to exceed" caps), not payments.

### 6.3 Tax agreements and redevelopment plans (ordinances)

| No. | Title | Introduced | Status | Adoption evidence |
|---|---|---|---|---|
| 3327 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE HOFFMAN-LAROCHE REDEVELOPMENT PLAN FOR PHASE… | 2015-10-16 | adopted: roll call recorded | 2015-10-16 AYE 5 NAY 0 ABST 0 ABS 0 [certified_grid] 2015-10-16_minutes_Minutes… |
| 3341 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE HOFFMANN-LAROCHE REDEVELOPMENT PLAN FOR PHAS… | 2016-06-21 | adopted: roll call recorded | 2016-07-19 AYE 4 NAY 0 ABST 0 ABS 1 [certified_grid] 2016-07-19_ordinance_BOC_O… |
| 3346 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH KINGSLAND STREET URBAN RENEW AL, LLC AND GRANTING ATA X E… | 2016-08-02 | adopted: roll call recorded | 2016-08-16 AYE 3 NAY 0 ABST 0 ABS 2 [certified_grid] 2016-08-16_ordinance_Ord_3… |
| 3347 | AN ORDINANCE OF THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY, PROVIDING FOR THE SPECIAL ASSESSMENT OF THE COST OF CERTAIN IMPR… | 2016-08-02 | adopted: roll call recorded | 2016-08-16 AYE 3 NAY 0 ABST 0 ABS 2 [certified_grid] 2016-08-16_ordinance_Ord_3… |
| 3392 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE NUTLEY PHASE IIA REDEVELOPMENT PLAN | 2018-07-17 | adopted: roll call recorded | 2018-08-07 AYE 5 NAY 0 ABST 0 ABS 0 [certified_grid] 2018-08-07_ordinance_Ord_3… |
| 3411 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… | 2018-12-04 | adoption roll call recorded with fewer than the required AYE votes (see tally) | 2019-02-19 AYE 0 NAY 5 ABST 0 ABS 0 [transcript] 2019-02-19_minutes_Minutes_cfc… |
| 3412 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… | 2018-12-04 | adoption roll call recorded with fewer than the required AYE votes (see tally) | 2019-02-19 AYE 0 NAY 5 ABST 0 ABS 0 [transcript] 2019-02-19_minutes_Minutes_cfc… |
| 3416 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… | 2019-02-19 | adopted: roll call recorded | 2019-03-05 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2019-03-05_minutes_Minutes_a68… |
| 3417 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEM… | 2019-02-19 | adopted: roll call recorded | 2019-03-05 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2019-03-05_minutes_Minutes_a68… |
| 3446 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE AMENDED NUTLEY PHASE IIA REDEVELOPMENT PLAN | 2020-07-09 | introduction only in the online record |  |
| 3452 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE NUTLEY HLR PHASE III REDEVELOPMENT PLAN | 2020-08-18 | adopted: roll call recorded | 2020-10-06 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2020-10-06_minutes_Minutes_bde… |
| 3486 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE FRANKLIN AVENUE REDEVELOPMENT PLAN | 2022-01-18 | adopted: roll call recorded | 2022-02-15 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2022-02-15_minutes_BOC_Minutes… |
| 3497 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE FORMER DIAMOND SPRINGS RESTAURANT & BEACH CL… | 2022-07-19 | adopted: roll call recorded | 2022-08-16 AYE 4 NAY 0 ABST 0 ABS 1 [transcript] 2022-08-16_minutes_BOC_Minutes… |
| 3501 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESSEX ADOPTING THE FRANKLIN AVENUE REDEVELOPMENT PLAN |  | adopted: roll call recorded | 2022-11-01 AYE 4 NAY 0 ABST 0 ABS 1 [transcript] 2022-11-01_minutes_BOC_Minutes… |
| 3562 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH DIAMOND SPRING REAL ESTATE INVESTMENT URBAN RENEWAL, INC.… | 2024-08-06 | adopted: roll call recorded | 2024-09-03 AYE 4 NAY 0 ABST 1 ABS 0 [certified_grid] 2024-09-03_ordinance_BOC_O… |
| 3571 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH NUTLEY TOWN CENTER REDEVELOPERS URBAN RENEWAL ENTITY, LLC… | 2024-11-07 | adopted: roll call recorded | 2024-12-03 AYE 5 NAY 0 ABST 0 ABS 0 [certified_grid] 2024-12-03_ordinance_BOC_O… |
| 3576 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE ASSIGNMENT AND ASSUMPTION OF THE FINANCIAL AGREEMENT FROM DIAMOND SPRING REAL ESTATE INVESTMENT U… | 2024-12-17 | adopted: roll call recorded | 2025-01-07 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2025-01-07_minutes_BOC_Meeting… |
| 3589 | AN ORDINANCE ADOPTING ROCHE SOUTHSIDE KINGSLAND STREET REDEVELOPMENT PLAN. THIS ORDINANCE CREATES AN OVERLAY ZONE FOR THE REDEVELOPMENT OF PROPERTY I… | 2025-06-17 | adopted: roll call recorded | 2025-07-01 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2025-07-01_minutes_BOC_Minutes… |
| 3590 | AN ORDINANCE ADOPTING ROCHE INNOVATION CENTER REDEVELOPMENT PLAN. THIS ORDINANCE CREATES AN OVERLAY ZONE FOR THE REDEVELOPMENT OF PROPERTY IDENTIFIED… | 2025-06-17 | adopted: roll call recorded | 2025-07-01 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2025-07-01_minutes_BOC_Minutes… |
| 3600 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WITH PB ON3 ONE MOLECULE URBAN RENEWAL, LLC, AND GRANTING A TA… | 2025-09-02; 2025-09-03 | adopted: roll call recorded | 2025-10-07 AYE 5 NAY 0 ABST 0 ABS 0 [transcript] 2025-10-07_minutes_BOC_Minutes… |
| 3617 | AN ORDINANCE ADOPTING ROCHE TOWNHOME REDEVELOPMENT PLAN. THIS ORDINANCE CREATES AN OVERLAY ZONE FOR THE REDEVELOPMENT OF PROPERTY IDENTIFIED AS BLOCK… | 2026-06-16 | adopted: roll call recorded | 2026-07-07 AYE 5 NAY 0 ABST 0 ABS 0 [certified_grid] 2026-07-07_ordinance_BOC_O… |


### 6.4 State financial oversight: Transitional Aid agreements

| Date | Measure | Agenda text | Source |
|---|---|---|---|
| 2015-12-15 | RES 367-15 | Authorize Memorandum of Agreement for the Receipt of 2015 Calendar Year Transitional Aid to Localities | `2015-12-15_agenda_Agenda_470546.pdf` p.2 |
| 2016-12-20 | RES 334-16 | Authorized to execute the Memorandum of Agreement for the Receipt of 2016 Calendar Year Transitional Aid to Localities between the Division of Local Government Services and the Township of Nutley | `2016-12-20_agenda_Agenda_1dadfa.pdf` p.2 |
| 2017-10-03 | RES 213-17 | Authorized to execute the Memorandum of Agreement For the Receipt of 2017 Calendar Year Transitional Aid to Localities between the Division of Local Government Services and the Township of Nutley / $… | `2017-10-03_agenda_Agenda_29c6a6.pdf` p.4 |
| 2019-12-03 | RES 323-19 | Execution of a Memorandum of Understanding between the Division of Local Government Services and the Township of Nutley for the receipt of 2019 Transitional Aid | `2019-12-03_agenda_Agenda_b663b7.pdf` p.3 |
| 2020-11-17 | RES 266-20 | Memorandum of Understanding for 2020 Transitional Aid | `2020-11-17_agenda_Agenda_edb2af.pdf` p.2 |
| 2021-10-05 | RES 257-20 | Memorandum of Understanding for 2021 Transitional Aid | `2021-10-05_agenda_BOC_Agenda_-_10-5-21_84ad95.pdf` p.3 |
| 2022-02-15 | RES 63-22 | Memorandum of Agreement for the Receipt of payment of Transitional Aid funds in the amount of eight hundred thousand dollars ($800,000) to the Township in support of its budget. | `2022-02-15_agenda_BOC_Agenda_-_2-15-22_5c384d.pdf` p.3 |


Why, in the Board's words (2014): "1 and this concerns adding the transitional aid that we received from Trenton to offset the potential losses from the Hoffman J La Roche property." (`2014-05-20_minutes_Minutes_932f91.pdf` p.15)


### 6.5 Closed (executive) sessions and the topics the Board gave for them

Meeting dates with a recorded motion or resolution to go into closed session: **294**. Each stated topic, with its page, is in `reports/closed_sessions.csv`. N.J.S.A. 10:4-12(b) lists the only topics that may be discussed in private; 10:4-13 requires the resolution to say when the discussion can be made public.

| Year | Dates with a closed session |
|---|---|
| 2009 | 7 |
| 2010 | 16 |
| 2011 | 7 |
| 2012 | 15 |
| 2013 | 18 |
| 2014 | 12 |
| 2015 | 12 |
| 2016 | 22 |
| 2017 | 25 |
| 2018 | 20 |
| 2019 | 23 |
| 2020 | 19 |
| 2021 | 17 |
| 2022 | 21 |
| 2023 | 22 |
| 2024 | 15 |
| 2025 | 14 |
| 2026 | 9 |


| Topic given | Meeting dates |
|---|---|
| Contract negotiations | 200 |
| Litigation | 200 |
| Personnel | 93 |
| Real property | 17 |
| Attorney-client privilege | 12 |
| Public safety | 3 |
| Tax matters | 1 |
| Other | 1 |


### 6.6 Bill-list payments

**258** bill lists (2016-01-05 to 2026-12-01), **54,742** payment lines. 223 lists add up exactly to their printed total; 30 do not (mostly 2016 scans) and 5 print no total, so sums that use them are marked. Every line, with its file and page, is in `reports/payments.csv`.

Largest payees by total (school and county taxes, health benefits, pensions and bond payments are money the Township passes on, not purchases). One payee printed several ways ('CEDE & CO', 'CEDE & COMPANY') is combined when the names differ only in punctuation and words such as OF, ACCT, CO, INC, NJ:

| Payee (most frequent spelling) | Spellings | Lines | Total ($) | First list | Last list |
|---|---|---|---|---|---|
| TREASURER OF SCHOOL MONEY ACCT | 3 | 244 | 639,099,705.00 | 2016-01-05 | 2026-12-01 |
| COUNTY OF ESSEX, NEW JERSEY | 4 | 73 | 211,502,485.89 | 2016-02-02 | 2026-12-01 |
| CEDE & COMPANY | 2 | 61 | 59,430,205.20 | 2016-03-01 | 2026-04-07 |
| NJSH BP-ACTIVE | 1 | 125 | 58,191,663.43 | 2016-01-05 | 2026-12-01 |
| POLICE & FIRE RETIRE SYSTEM | 1 | 14 | 32,812,886.61 | 2018-06-19 | 2026-04-21 |
| PASSAIC VALLEY SEWERAGE COMM | 1 | 43 | 32,541,844.72 | 2018-04-17 | 2026-10-20 |
| NJSHBP - RETIREE | 1 | 121 | 26,331,614.21 | 2016-01-05 | 2026-12-01 |
| TREASURER SCHOOL | 2 | 8 | 18,827,420.00 | 2016-06-21 | 2017-12-05 |
| NUTLEY FREE PUBLIC LIBRARY | 1 | 39 | 15,972,091.31 | 2016-05-03 | 2026-12-01 |
| F.BASSO,JR.RUBBISH REMOVAL INC | 2 | 211 | 12,148,263.50 | 2018-03-06 | 2026-12-01 |
| PUBLIC EMPLOYEES RET. SYSTEM | 1 | 17 | 11,575,473.18 | 2018-03-06 | 2026-04-21 |
| T/N PAYROLL AGENCY ACCOUNT | 7 | 545 | 10,290,573.42 | 2016-01-19 | 2026-12-01 |
| NORTH JERSEY DIST. WATER SUPP | 1 | 30 | 9,296,584.50 | 2018-06-19 | 2026-06-16 |
| 777 NUTLEY, LLC | 1 | 13 | 9,046,750.00 | 2025-01-21 | 2026-12-01 |
| SUBURBAN METRO JIF | 1 | 19 | 8,974,556.64 | 2021-04-20 | 2026-07-07 |
| PASSAIC VALLEY WATER COM M | 2 | 237 | 8,527,286.84 | 2016-02-02 | 2026-11-05 |
| ESSEX CTY. UTIL.AUTH.RESOURCE | 1 | 77 | 6,775,021.07 | 2018-02-20 | 2024-08-20 |
| JPMORGAN CHASE BANK | 1 | 1 | 6,032,839.87 | 2021-04-06 | 2021-04-06 |
| COUNTY OF ESSEX NJ TREASURY | 1 | 1 | 4,763,257.22 | 2016-08-02 | 2016-08-02 |
| P.S.E.& G. COMPANY | 1 | 1380 | 3,538,549.63 | 2018-02-06 | 2024-08-06 |


Bill items a member voted on separately ("Aye, with the exception of Item ..."), matched to the bill list by P.O. number: **12**. Only Commissioner Tucci's vote on 18-01934 comes with a reason; for the others the table states who, what and where.

| Date | Member | P.O. | Payee | Amount ($) | What the member said | Minutes | Bill list |
|---|---|---|---|---|---|---|---|
| 2013-03-05 | TUCCI | 13-00439 | (bill list not online) |  | I vote yes and I'd like to abstain on 13-00439 in public safety also. | 2013-03-05_minutes_Minutes_8169d6.pdf p.4 |  |
| 2013-06-04 | TUCCI | 13-01693 | (bill list not online) |  | Yes, but I want to abstain on one P.O., P.O. number 13-01693. … MADAM CLERK: I just want to verify the dollar amount. … I abstain on that one item, but I vote… | 2013-06-04_minutes_Minutes_12af9b.pdf p.6 |  |
| 2018-01-02 | ROGERS | 18-00015 | NJSHBP RETIREES | 210,077.73 | I vote yes. I abstain on the PO 18-00015. | 2018-01-02_minutes_Minutes_50ebbb.pdf p.10 | 2018-01-02_bill_list_Bill_List_27f608.pdf p.1 |
| 2018-09-18 | ROGERS | 18-01934 | (not on that day's posted list) |  | I'm voting aye, with the exception of 18-01934. I vote no at this time. | 2018-09-18_minutes_Minutes_e50ccc.pdf p.13 |  |
| 2018-09-18 | TUCCI | 18-01934 | (not on that day's posted list) |  | I vote yes, with the exception of Item 18-01934, which I'm voting no on, because I do not believe it's a proper expenditure of taxpayer money and it's outside… | 2018-09-18_minutes_Minutes_e50ccc.pdf p.13 |  |
| 2018-09-18 | PETRACCO | 18-01934 | (not on that day's posted list) |  | I vote no -- I vote aye, except for 18-01934. | 2018-09-18_minutes_Minutes_e50ccc.pdf p.14 |  |
| 2025-05-06 | TUCCI | 25-00890 | 777 NUTLEY,LLC | 697,000.00 | Aye, with the exception of Item Number 25-00890. I abstain on that one. | 2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf p.6 | 2025-05-06_bill_list_BOC_Bill_List_-_5-6-25_ab71fb.pdf p.2 |
| 2025-06-03 | TUCCI | 25-00890 | 777 NUTLEY,LLC | 500,000.00 | Aye, with the exception of Item Number 25-00890, which I abstain on. | 2025-06-03_minutes_BOC_Minutes_-_6-3-25_2dc034.pdf p.10 | 2025-06-03_bill_list_BOC_Bill_List_-_6-3-25_ddc2e8.pdf p.1 |
| 2025-06-17 | TUCCI | 25-00890 | 777 NUTLEY,LLC | 990,000.00 | Aye, with the exception of Item Number 25-00890, which I abstain on. | 2025-06-17_minutes_BOC_Minutes_-_6-17-25_fe1659.pdf p.14 | 2025-06-17_bill_list_BOC_Bill_List_-_6-17-25_805707.pdf p.1 |
| 2025-07-15 | TUCCI | 25-00890 | 777 NUTLEY,LLC | 455,000.00 | Aye, with the exception of Item Number 2500890, which I abstain on. | 2025-07-15_minutes_BOC_Minutes_-_7-15-25_04ac0d.pdf p.9 | 2025-07-15_bill_list_BOC_Bill_List_-_7-15-25_a4c813.pdf p.1 |
| 2025-12-02 | TUCCI | 25-04024 | GUARDIAN TITLE SERVICES, LLC | 24,442.00 | Aye, with the exception of Item Number 25-04024. | 2025-12-02_minutes_BOC_Minutes_-_12-2-25_4d9c5b.pdf p.5 | 2025-12-02_bill_list_BOC_Bill_List_-_12-2-25_77d4b9.pdf p.2 |
| 2025-12-16 | TUCCI | 25-00278 | INGLESINO TAYLOR | 58,589.55 | Aye, with the exception of Item Number 25-00278. I abstain on that one. | 2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf p.5 | 2025-12-16_bill_list_BOC_Bill_List_-_12-16-25_3d868c.pdf p.2 |


Lines the Board took off a list, or corrected, at a meeting. The totals in this report count what stood afterwards, not what the list prints:

| List | P.O. | Printed ($) | Afterwards ($) | What was said | Minutes | Bill list |
|---|---|---|---|---|---|---|
| 2016-02-02 | 15-04791 | 45,825.67 | taken off | "Number 15-04791 and 16-00268 were not paid on that February (inaudible) removed and they're included on tonight's bill list for February 16th in the revised amounts." | `2016-02-16_minutes_Minutes_67496e.pdf` p.6 | `2016-02-02_bill_list_Bill_List_2e9dcf.pdf` p.1 |
| 2016-02-02 | 16-00268 | 4,523,103.80 | taken off | "Number 15-04791 and 16-00268 were not paid on that February (inaudible) removed and they're included on tonight's bill list for February 16th in the revised amounts." | `2016-02-16_minutes_Minutes_67496e.pdf` p.6 | `2016-02-02_bill_list_Bill_List_2e9dcf.pdf` p.1 |
| 2017-05-16 | 17-01577 | 38,625.00 | 19,875.00 | "For line item 17-01577, it was CEDE & Company, it was read as $38,625. The correct amount is $19,875." | `2017-06-08_minutes_Minutes_1b9ad0.pdf` p.54 | `2017-05-16_bill_list_Bill_List_9c5e76.pdf` p.1 |
| 2018-09-04 | 18-02718 | 51.95 | taken off | "I'm going to pull 2718 from the bill list." | `2018-09-04_minutes_Minutes_8fb05d.pdf` p.44 | `2018-09-04_bill_list_Bill_List_7708f1.pdf` p.10 |
| 2018-09-04 | 18-01934 | 2,500.00 | taken off | "COMMISSIONER EVANS: As well as 18-1934." | `2018-09-04_minutes_Minutes_8fb05d.pdf` p.44 | `2018-09-04_bill_list_Bill_List_7708f1.pdf` p.1 |


### 6.7 Campaign finance (outside record supplied by the user)

These figures come from a Word document the user supplied (`outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx`), a compilation of NJ ELEC's online summary tables. It is **not a Township record** and has not been checked against ELEC, whose website refuses automated access. ELEC's summary shows $0.00 for many older or paper filings, so a zero is not proof that no money was raised. The document lists no individual donors; the itemized contributions in 6.8 do.

| Member | Election | Race | ELEC id | Contributions ($) | Expenses ($) | Reports | Reports received | Township records | Source |
|---|---|---|---|---|---|---|---|---|---|
| Thomas J. Evans | 2028 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 509839 | 0.00 | 0.00 | 1 | 2026-10-13 to 2026-10-13 | election not yet held | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2024 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 459882 | 0.00 | 29,276.50 | 18 | 2024-05-06 to 2026-10-19 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2020 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 389430 | 63,100.00 | 45,565.05 | 28 | 2018-07-16 to 2024-07-15 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2016 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 352369 | 19,400.00 | 0.00 | 11 | 2015-04-10 to 2016-07-12 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2012 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 291963 | 27,395.00 | 0.00 | 21 | 2008-07-17 to 2012-06-29 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2008 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 277797 | 0.00 | 0.00 | 11 | 2006-12-14 to 2008-07-17 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2004 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 253508 | 0.00 | 0.00 | 5 | 2004-01-26 to 2004-07-15 | before the online record (2008) | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| Thomas J. Evans | 2003 General | Nutley Town, Municipal Office, Nonpartisan | 251304 | 0.00 | 0.00 | 4 | 2003-10-06 to 2003-11-06 | Nutley Town race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 4 |
| John V. Kelly, III | 2024 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 450907 | 42,103.63 | 58,720.56 | 12 | 2023-07-11 to 2024-06-03 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 3 |
| John V. Kelly, III | 2020 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 385702 | 350.00 | 0.00 | 11 | 2017-08-23 to 2020-06-11 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 3 |
| John V. Kelly, III | 2016 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 356717 | 10,848.98 | 0.00 | 13 | 2015-09-30 to 2017-08-23 | not on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 3 |
| John V. Kelly, III | 2014 General | Essex County, County Commissioner, Republican | 343638 | 18,550.00 | 0.00 | 11 | 2014-10-06 to 2015-10-16 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 3 |
| John V. Kelly, III | 2014 Primary | Essex County, County Commissioner, Republican | 339406 | 16,798.00 | 0.00 | 8 | 2014-04-07 to 2014-06-20 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 3 |
| Alphonse Petracco | 2024 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 459613 | 81,785.00 | 111,126.45 | 31 | 2024-02-26 to 2026-10-15 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 5 |
| Alphonse Petracco | 2020 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 379602 | 18,675.00 | 3,523.80 | 30 | 2017-07-20 to 2024-02-27 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 5 |
| Alphonse Petracco | 2016 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 331203 | 37,220.00 | 0.00 | 24 | 2013-04-17 to 2017-06-01 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 5 |
| Alphonse Petracco | 2012 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 306199 | 28,545.00 | 0.00 | 15 | 2010-06-11 to 2013-01-14 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 5 |
| Alphonse Petracco | 2008 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 284848 | 0.00 | 0.00 | 7 | 2007-11-08 to 2008-06-13 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 5 |
| Joseph P. Scarpelli | 2024 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 459650 | 15,075.00 | 54,293.39 | 12 | 2024-02-28 to 2024-06-04 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2020 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 406956 | 1,390.00 | 0.00 | 5 | 2019-10-21 to 2020-06-03 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2016 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 361388 | 13,625.00 | 0.00 | 7 | 2016-01-20 to 2020-03-19 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2012 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 320827 | 2,605.00 | 0.00 | 6 | 2012-04-05 to 2013-07-16 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2008 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 281426 | 0.00 | 0.00 | 23 | 2007-05-09 to 2012-01-13 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2002 General | Essex County, County Commissioner, Republican | 241375 | 0.00 | 0.00 | 18 | 2002-07-08 to 2005-10-17 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 2002 Primary | Essex County, County Commissioner, Republican | 229688 | 0.00 | 0.00 | 13 | 2001-01-16 to 2002-06-24 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 1999 Primary | Essex County, County Commissioner, Republican | 213333 | 0.00 | 0.00 | 4 | 1999-01-14 to 1999-06-28 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 1996 General | Essex County, County Commissioner, Republican | 117917 | 0.00 | 0.00 | 13 | 1996-10-04 to 1999-01-14 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Joseph P. Scarpelli | 1996 Primary | Essex County, County Commissioner, Republican | 167059 | 0.00 | 0.00 | 5 | 1996-05-06 to 1996-07-01 | Essex County race | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 6 |
| Mauro G. Tucci | 2028 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 466182 | 12,375.00 | 15,465.63 | 10 | 2024-10-08 to 2026-10-07 | election not yet held | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2024 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 414626 | 47,870.00 | 129,236.91 | 20 | 2020-08-10 to 2024-10-10 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2020 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 366883 | 36,675.00 | 86,919.37 | 19 | 2016-06-28 to 2020-05-29 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2016 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 322959 | 40,010.00 | 108,822.38 | 22 | 2012-05-29 to 2016-07-12 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2012 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 292598 | 29,204.09 | 78,289.15 | 18 | 2008-10-15 to 2012-05-29 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2008 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 267457 | 0.00 | 0.00 | 23 | 2005-10-14 to 2009-03-16 | on the Board after this election | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2004 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 228955 | 0.00 | 0.00 | 28 | 2000-10-16 to 2006-04-17 | before the online record (2008) | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 2000 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 221909 | 0.00 | 0.00 | 6 | 2000-03-21 to 2000-05-30 | before the online record (2008) | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |
| Mauro G. Tucci | 1992 Municipal - May | Nutley Town, Municipal Office, Nonpartisan | 179838 | 0.00 | 0.00 | 6 | 1992-04-14 to 1992-10-06 | before the online record (2008) | outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx sect. 7 |


Totals per member (the document's own summary table gives the same sums):

| Member | Elections | Contributions ($) | Expenses ($) |
|---|---|---|---|
| Alphonse Petracco | 5 | 166,225.00 | 114,650.25 |
| Mauro G. Tucci | 9 | 166,134.09 | 418,733.44 |
| Thomas J. Evans | 8 | 109,895.00 | 74,841.55 |
| John V. Kelly, III | 5 | 88,650.61 | 58,720.56 |
| Joseph P. Scarpelli | 10 | 32,695.00 | 54,293.39 |


In **9** of 37 elections the reported expenses exceed the reported contributions. The summary tables do not show starting or ending cash balances, so this document cannot say where the difference came from (money carried over from an earlier campaign would explain it, but that is not shown here).

| Member | Election | Contributions ($) | Expenses ($) |
|---|---|---|---|
| Thomas J. Evans | 2024 Municipal - May | 0.00 | 29,276.50 |
| John V. Kelly, III | 2024 Municipal - May | 42,103.63 | 58,720.56 |
| Alphonse Petracco | 2024 Municipal - May | 81,785.00 | 111,126.45 |
| Joseph P. Scarpelli | 2024 Municipal - May | 15,075.00 | 54,293.39 |
| Mauro G. Tucci | 2028 Municipal - May | 12,375.00 | 15,465.63 |
| Mauro G. Tucci | 2024 Municipal - May | 47,870.00 | 129,236.91 |
| Mauro G. Tucci | 2020 Municipal - May | 36,675.00 | 86,919.37 |
| Mauro G. Tucci | 2016 Municipal - May | 40,010.00 | 108,822.38 |
| Mauro G. Tucci | 2012 Municipal - May | 29,204.09 | 78,289.15 |


In the Township's own records, **83** resolutions (2016-02-16 to 2026-11-05) state that the contractor filed a *Business Entity Disclosure of Campaign Contributions* with the Clerk (N.J.S.A. 19:44A-20.26). Those disclosure forms are kept by the Clerk and are not posted online (an OPRA request to the Clerk would get them); 6.8 compares ELEC's itemized contributions, which the user exported, with the payments in 6.6.


### 6.8 Campaign contributions and Township payees (outside record supplied by the user)

`outside_All_Nutley_BoC_ELEC_Contributions.xlsx` is ELEC's itemized contribution list for the five current commissioners, exported by the user: **1,243** contributions, 2009-05-19 to 2026-06-02, $563,599.70 in all. It is **not a Township record** and could not be checked against ELEC's website, which refuses automated access. As a consistency check, the itemized amounts add up exactly to the summary totals in 6.7 for **21 of 21** elections that appear in both. Cite a contribution by its spreadsheet row (each row is stored as one page of the file).

| Recipient | Contributions | Total ($) | From individuals ($) | From businesses ($) | From PACs and unions ($) | Unitemized small gifts ($) | Other ($) |
|---|---|---|---|---|---|---|---|
| PETRACCO | 560 | 166,225.00 | 94,015.00 | 30,510.00 | 36,600.00 | 0.00 | 5,100.00 |
| TUCCI | 287 | 166,134.09 | 111,120.00 | 27,800.00 | 1,550.00 | 16,870.00 | 8,794.09 |
| EVANS | 104 | 109,895.00 | 62,445.00 | 11,750.00 | 400.00 | 31,300.00 | 4,000.00 |
| KELLY | 183 | 88,650.61 | 63,944.63 | 16,505.00 | 1,300.00 | 987.00 | 5,913.98 |
| SCARPELLI | 109 | 32,695.00 | 31,895.00 | 0.00 | 500.00 | 0.00 | 300.00 |


The 20 largest givers that are organisations (unions, PACs, party and candidate committees, businesses).

| Giver | ELEC type | Gifts | Total ($) | To | First | Last | Sheet rows |
|---|---|---|---|---|---|---|---|
| ATU SPECIAL HOLDING ACCOUNT | TRADE ASSOCIATION PAC | 3 | 32,800.00 | PETRACCO | 2023-10-19 | 2026-06-02 | 319,320,321 |
| NUTLEY PARK SHOP RITE INC | BUSINESS/CORP | 8 | 8,800.00 | KELLY,EVANS,PETRACCO,TUCCI | 2010-05-20 | 2024-04-04 | 2,14,187,237,314,980,981,1099 |
| JAMIES CIGAR BAR AND RESTAURANT INC | BUSINESS/CORP | 5 | 6,000.00 | TUCCI | 2016-02-08 | 2024-03-21 | 979,982,1039,1040,1103 |
| NUTLEY SHOP RITE | NOT PROVIDED | 5 | 4,000.00 | PETRACCO,TUCCI | 2013-03-14 | 2025-09-18 | 322,323,534,540,1035 |
| ESSEX HUDSON UROLOGY | BUSINESS/CORP | 2 | 3,500.00 | KELLY | 2014-05-10 | 2023-05-20 | 3,164 |
| CAPUTO RALPH FOR ASSEMBLY EFO | CAMPAIGN FUND | 5 | 3,294.09 | TUCCI | 2011-04-10 | 2016-02-12 | 1105,1106,1107,1208,1209 |
| ALL PURPOSE CLEANING INC | BUSINESS/CORP | 1 | 3,000.00 | PETRACCO | 2024-04-30 | 2024-04-30 | 302 |
| ELECTION FUND OF RALPH CAPUTO | CANDIDATE COMMITTEE | 3 | 3,000.00 | TUCCI | 2020-02-10 | 2024-03-21 | 988,989,1045 |
| PETRONIO SHOE PRODUCTS CORP | BUSINESS/CORP | 2 | 2,750.00 | EVANS,PETRACCO | 2015-04-21 | 2016-04-21 | 218,535 |
| N. AMERICAN EAGLE CONSTRUCTION, LLC | BUSINESS/CORP | 1 | 2,600.00 | EVANS | 2024-02-20 | 2024-02-20 | 188 |
| RALPH CAPUTO FOR ASSEMBLY | CAMPAIGN FUND | 2 | 2,500.00 | TUCCI | 2017-11-02 | 2019-02-27 | 1041,1042 |
| SERAFIN EXCAVATING LLC | BUSINESS/CORP | 1 | 2,500.00 | PETRACCO | 2016-01-30 | 2016-01-30 | 541 |
| TIDEWATER MGMT CORP | BUSINESS/CORP | 1 | 2,500.00 | EVANS | 2015-05-08 | 2015-05-08 | 224 |
| VIOLA BROTHERS INC | BUSINESS/CORP | 1 | 2,500.00 | PETRACCO | 2016-03-15 | 2016-03-15 | 536 |
| EMPIRE HOME IMPROVEMENTS INC | BUSINESS/CORP | 3 | 2,250.00 | TUCCI | 2011-11-30 | 2018-01-11 | 1033,1104,1204 |
| ESSEX NEPHROLOGY & MEDICAL CENTER | BUSINESS/CORP | 2 | 2,000.00 | KELLY | 2014-06-07 | 2023-06-07 | 4,159 |
| NUTLEY PBA LOCAL 33 | UNION | 2 | 1,875.00 | PETRACCO | 2018-01-12 | 2019-11-01 | 485,487 |
| FRELINGHUYSEN FOR CONGRESS | CAMPAIGN FUND | 3 | 1,750.00 | KELLY | 2014-09-11 | 2014-10-28 | 132,133,134 |
| IBEW PAC EDUCATIONAL FUND | BUSINESS/CORP | 5 | 1,700.00 | PETRACCO,TUCCI | 2015-06-20 | 2025-09-30 | 293,297,312,544,1108 |
| ROCK CITY TATTOO INC | BUSINESS/CORP | 3 | 1,700.00 | PETRACCO,TUCCI | 2015-06-20 | 2018-07-05 | 480,542,1032 |


**76** contributions ($17,820.00) came from people who gave the Township of Nutley as their employer: TUCCI 29 ($7,000.00), PETRACCO 24 ($4,080.00), SCARPELLI 16 ($5,350.00), EVANS 7 ($1,390.00). Township employees may lawfully give to campaigns; this is listed because the commissioners direct the departments they work in.


**Givers whose name matches a payee on the Township's bill lists.** This is a match of *names*: '(similar name)' means one name begins with the other. An employee who lists a firm as employer is not the firm.

| Payee is | Name in ELEC | To | Gifts | Given ($) | Given | Bill-list payee | Payments | Paid ($) | Paid | Resolutions naming the payee |
|---|---|---|---|---|---|---|---|---|---|---|
| giver's employer (similar name) | PASSAIC VALLEY SEWERAGE COMMISSIONERS | TUCCI | 1 | 700.00 | 2019-02-27 to 2019-02-27 | PASSAIC VALLEY SEW; PASSAIC VALLEY SEWER; PASSAIC… | 50 | 36,445,106.57 | 2016-02-02 to 2026-10-20 |  |
| giver's employer (similar name) | PASSAIC VALLEY WATER COMMISSION | TUCCI | 1 | 200.00 | 2017-11-02 to 2017-11-02 | PASSAIC VALLEY WATER; PASSAIC VALLEY WATER COM; P… | 254 | 8,974,311.32 | 2016-02-02 to 2026-11-05 |  |
| the giver | GABRIELE ROOFING & SIDING INC | TUCCI | 1 | 500.00 | 2016-02-12 to 2016-02-12 | GABRIELE ROOFING & SIDING INC | 49 | 895,040.00 | 2018-09-04 to 2026-09-01 | RES 274-18 (2018-11-20); RES 116-20 (2020-05-19); RES 166-21 (2021-07-06); RES 194-22 (20… |
| the giver | TURN OUT UNIFORMS, INC | PETRACCO | 1 | 200.00 | 2025-10-02 to 2025-10-02 | TURNO UT UNIFORMS; TURNOUT UN IFORMS; TURNOUT UN.… | 973 | 618,542.02 | 2016-01-19 to 2026-12-01 | RES 136-10 (2010-05-18); RES 156-11 (2011-07-19); RES 133-12 (2012-05-15); RES 141-13 (20… |
| giver's employer | TURN OUT UNIFORMS | TUCCI | 1 | 250.00 | 2016-02-12 to 2016-02-12 | TURNO UT UNIFORMS; TURNOUT UN IFORMS; TURNOUT UN.… | 973 | 618,542.02 | 2016-01-19 to 2026-12-01 | RES 136-10 (2010-05-18); RES 156-11 (2011-07-19); RES 133-12 (2012-05-15); RES 141-13 (20… |
| giver's employer | TURN OUT FIRE AND SAFETY | TUCCI | 1 | 200.00 | 2019-02-27 to 2019-02-27 | TURN-OUT FIRE & SAFETY; TURNOUT FIRE & SAFETY; TU… | 557 | 453,622.21 | 2016-01-19 to 2026-10-20 |  |
| giver's employer | MILLENNIUM STRATEGIES LLC | TUCCI | 1 | 250.00 | 2011-12-07 to 2011-12-07 | MILLENNIUM STRATEGIES LLC | 118 | 452,625.80 | 2018-04-03 to 2026-11-05 | RES 206-10 (2010-08-17); RES 64-13 (2013-02-19); RES 65-15 (2015-03-03); RES 69-16 (2016-… |
| giver's employer | THOMAS GRECO PUBLISHING | PETRACCO | 1 | 500.00 | 2019-11-01 to 2019-11-01 | THOMAS GRECO PUBLISHING, INC | 57 | 379,250.00 | 2022-02-15 to 2026-12-01 | RES 323-21 (2021-11-30); RES 127-22 (2022-04-19); RES 270-22 (2022-10-04); RES 230-23 (20… |
| giver's employer | THOMAS GRECO PUBLISHING | SCARPELLI | 1 | 500.00 | 2020-03-10 to 2020-03-10 | THOMAS GRECO PUBLISHING, INC | 57 | 379,250.00 | 2022-02-15 to 2026-12-01 | RES 323-21 (2021-11-30); RES 127-22 (2022-04-19); RES 270-22 (2022-10-04); RES 230-23 (20… |
| the giver | THOMAS GRECO PUBLISHING INC | TUCCI | 1 | 500.00 | 2012-04-10 to 2012-04-10 | THOMAS GRECO PUBLISHING, INC | 57 | 379,250.00 | 2022-02-15 to 2026-12-01 | RES 323-21 (2021-11-30); RES 127-22 (2022-04-19); RES 270-22 (2022-10-04); RES 230-23 (20… |
| giver's employer | THOMAS GRECO PUBLISHING | TUCCI | 2 | 1,000.00 | 2019-02-27 to 2020-02-25 | THOMAS GRECO PUBLISHING, INC | 57 | 379,250.00 | 2022-02-15 to 2026-12-01 | RES 323-21 (2021-11-30); RES 127-22 (2022-04-19); RES 270-22 (2022-10-04); RES 230-23 (20… |
| the giver | VIOLA BROTHERS INC | PETRACCO | 1 | 2,500.00 | 2016-03-15 to 2016-03-15 | VIOLA BROTHERS; VIOLA BROTHERS INC; VIOLA BROTHER… | 506 | 308,405.87 | 2016-01-19 to 2026-12-01 |  |
| giver's employer | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | TUCCI | 4 | 4,000.00 | 2020-03-16 to 2024-06-04 | O'TOOLE SCRIVO, LLC | 43 | 276,612.50 | 2024-02-20 to 2026-12-01 | RES 296-23 (2023-11-21); RES 214-24 (2024-08-20); RES 361-24 (2024-12-03); RES 8-25 (2025… |
| the giver | NUTLEY PARK SHOPRITE,NUTLEY PARK SHOPRITE INC | EVANS | 2 | 1,500.00 | 2010-05-20 to 2024-02-20 | NUTLEY PARK SHOP RITE; NUTLEY PARK SHOP-RITE; NUT… | 543 | 183,783.14 | 2016-01-19 to 2026-12-01 |  |
| the giver | NUTLEY PARK SHOPRITE INC,NUTLEY PARK SHOP RITE INC | KELLY | 2 | 1,000.00 | 2023-06-12 to 2023-10-16 | NUTLEY PARK SHOP RITE; NUTLEY PARK SHOP-RITE; NUT… | 543 | 183,783.14 | 2016-01-19 to 2026-12-01 |  |
| the giver | NUTLEY PARK SHOP RITE INC | PETRACCO | 1 | 1,000.00 | 2024-04-04 to 2024-04-04 | NUTLEY PARK SHOP RITE; NUTLEY PARK SHOP-RITE; NUT… | 543 | 183,783.14 | 2016-01-19 to 2026-12-01 |  |
| giver's employer | NUTLEY PARK SHOPRITE | SCARPELLI | 1 | 1,000.00 | 2024-04-21 to 2024-04-21 | NUTLEY PARK SHOP RITE; NUTLEY PARK SHOP-RITE; NUT… | 543 | 183,783.14 | 2016-01-19 to 2026-12-01 |  |
| the giver | NUTLEY PARK SHOPRITE INC | TUCCI | 3 | 5,300.00 | 2016-02-04 to 2024-03-21 | NUTLEY PARK SHOP RITE; NUTLEY PARK SHOP-RITE; NUT… | 543 | 183,783.14 | 2016-01-19 to 2026-12-01 |  |
| the giver (similar name) | ANTONELLI KANTOR RIVERA | PETRACCO | 2 | 1,300.00 | 2023-10-19 to 2024-04-04 | ANTONELLI KANTOR, P.C | 11 | 141,180.00 | 2023-04-04 to 2024-07-02 | RES 350-22 (2022-12-06); RES 304-23 (2023-12-05); RES 305-23 (2023-12-05); RES 294-24 (20… |
| the giver | ANTONELLI KANTOR RIVERA | PETRACCO | 2 | 1,300.00 | 2023-10-19 to 2024-04-04 | ANTONELLI KANTOR RIVERA PC; ANTONELLI KANTOR RIVE… | 20 | 135,625.00 | 2024-09-03 to 2026-09-01 | RES 350-22 (2022-12-06); RES 304-23 (2023-12-05); RES 305-23 (2023-12-05); RES 294-24 (20… |
| the giver | JOHN HOLLAND | PETRACCO | 1 | 100.00 | 2011-11-16 to 2011-11-16 | JOHN HOLLAND; JOHN U. HOLLAND | 22 | 133,087.20 | 2016-06-08 to 2026-12-01 |  |
| giver's employer | ALL CLEAR PLUMBING | PETRACCO | 1 | 500.00 | 2023-10-19 to 2023-10-19 | ALL CLEAR PLUMBING | 15 | 109,455.00 | 2022-02-15 to 2026-07-21 | RES 57-25 (2025-02-18); RES 291-25 (2025-11-05) |
| the giver | CHARLES KUCINSKI | PETRACCO | 1 | 200.00 | 2024-04-04 to 2024-04-04 | CHARLES KUCINSKI; CHARLES W. KUCINSKI | 19 | 105,463.20 | 2016-07-19 to 2026-06-16 |  |
| the giver | CHARLES KUCINSKI | SCARPELLI | 1 | 150.00 | 2016-04-12 to 2016-04-12 | CHARLES KUCINSKI; CHARLES W. KUCINSKI | 19 | 105,463.20 | 2016-07-19 to 2026-06-16 |  |
| giver's employer (similar name) | C WALTER SEARLE | TUCCI | 1 | 1,000.00 | 2011-12-01 to 2011-12-01 | C. WALTER SEARLE AGENCY; C. WALTER SEARLE AGNECY;… | 17 | 100,765.00 | 2016-12-20 to 2026-01-06 | RES 185-10 (2010-07-20); RES 90-11 (2011-04-07); RES 119-13 (2013-05-07); RES 66-15 (2015… |
| giver's employer (similar name) | DASSA HAINES ARCH GROUP | TUCCI | 1 | 250.00 | 2024-03-21 to 2024-03-21 | DASSA HAINES ARCHITECTS; DASSA HAINES ARCHITECTS… | 14 | 83,490.00 | 2018-04-03 to 2026-09-01 |  |
| the giver | NEGLIA ENGINEERING ASSOCIATES INC | TUCCI | 1 | 225.00 | 2019-02-27 to 2019-02-27 | NEGLIA ENGINEERING; NEGLIA ENGINEERING ASSOC; NEG… | 9 | 73,578.43 | 2016-12-20 to 2024-03-05 | RES 154-10 (2010-06-15); RES 30-11 (2011-02-15); RES 258-12 (2012-10-02); RES 100-13 (201… |
| the giver | RELIANCE GRAPHICS | KELLY | 1 | 200.00 | 2016-04-26 to 2016-04-26 | RELIANCE GRAPHICS | 3 | 67,322.81 | 2016-05-03 to 2024-08-06 | RES 58-12 (2012-02-21) |
| giver's employer (similar name) | IACULLO MARTINO LLC | SCARPELLI | 1 | 75.00 | 2016-04-12 to 2016-04-12 | IACULLO MARTINO & REINITZ | 9 | 54,152.53 | 2022-06-21 to 2024-09-17 | RES 112-22 (2022-04-05); RES 294-22 (2022-11-01); RES 323-23 (2023-12-19); RES 148-25 (20… |
| giver's employer (similar name) | IACULLO AND MARTINO,IACULLO & MARTINO LLC,IACULLO… | TUCCI | 5 | 3,250.00 | 2012-04-10 to 2020-03-16 | IACULLO MARTINO & REINITZ | 9 | 54,152.53 | 2022-06-21 to 2024-09-17 | RES 112-22 (2022-04-05); RES 294-22 (2022-11-01); RES 323-23 (2023-12-19); RES 148-25 (20… |
| giver's employer | IACULLO, MARTINO & REINITZ | TUCCI | 2 | 2,000.00 | 2024-06-05 to 2024-06-05 | IACULLO MARTINO & REINITZ | 9 | 54,152.53 | 2022-06-21 to 2024-09-17 | RES 112-22 (2022-04-05); RES 294-22 (2022-11-01); RES 323-23 (2023-12-19); RES 148-25 (20… |
| giver's employer | VERIZON | SCARPELLI | 1 | 250.00 | 2016-03-11 to 2016-03-11 | VERIZON; VERIZON I i | 207 | 38,113.77 | 2016-01-19 to 2022-09-06 | RES 134-12 (2012-05-15); RES 242-12 (2012-09-18); RES 184-16 (2016-07-19); RES 27-17 (201… |
| the giver | KARL ANDERSON | PETRACCO | 1 | 100.00 | 2025-09-16 to 2025-09-16 | KARL ANDERSON | 22 | 35,760.30 | 2016-06-08 to 2026-12-01 |  |
| giver's employer | ARTISTIC FENCE CO | TUCCI | 1 | 250.00 | 2024-04-09 to 2024-04-09 | ARTISTIC FENCE COMPANY | 48 | 32,076.77 | 2018-11-20 to 2026-12-01 |  |
| the giver (similar name) | GABRIELE ROOFING & SIDING INC | TUCCI | 1 | 500.00 | 2016-02-12 to 2016-02-12 | GABRIELE ROOF ING; GABRIELE ROOFING; GABRIELE ROO… | 9 | 26,400.00 | 2016-02-02 to 2024-05-07 | RES 274-18 (2018-11-20); RES 116-20 (2020-05-19); RES 166-21 (2021-07-06); RES 194-22 (20… |
| giver's employer | GACCIONE POMACO PC | TUCCI | 3 | 900.00 | 2012-04-10 to 2012-04-10 | GACCIONE POMACO PC; GACCIONE POMACO, PC | 18 | 24,709.50 | 2023-11-09 to 2026-09-01 | RES 168-23 (2023-08-15); RES 283-23 (2023-11-09); RES 333-24 (2024-11-21); RES 10-25 (202… |
| giver's employer | RALPHS PIZZERIA | KELLY | 2 | 400.00 | 2016-02-07 to 2016-02-09 | RALPH'S PIZZERIA; RALPHS PIZZERIA | 37 | 24,541.17 | 2016-01-19 to 2026-11-05 |  |
| the giver | RALPHS PIZZERIA | PETRACCO | 1 | 500.00 | 2016-01-20 to 2016-01-20 | RALPH'S PIZZERIA; RALPHS PIZZERIA | 37 | 24,541.17 | 2016-01-19 to 2026-11-05 |  |
| giver's employer | RALPHS PIZZERIA | TUCCI | 2 | 450.00 | 2019-02-27 to 2024-03-21 | RALPH'S PIZZERIA; RALPHS PIZZERIA | 37 | 24,541.17 | 2016-01-19 to 2026-11-05 |  |
| the giver | HARRY KIRK | TUCCI | 1 | 200.00 | 2011-11-23 to 2011-11-23 | HARRY KIRK | 15 | 22,106.40 | 2019-12-17 to 2026-12-01 | RES 214-16 (2016-09-06) |
| the giver | JOSEPH G VILLANO | TUCCI | 1 | 150.00 | 2016-01-26 to 2016-01-26 | JOSEPH VILLANO | 22 | 21,314.02 | 2016-09-20 to 2026-12-01 | RES 244-21 (2021-09-21); RES 15-22 (2022-01-18) |
| the giver | JOHN CAFONE | TUCCI | 1 | 250.00 | 2024-04-09 to 2024-04-09 | JOHN CAFONE | 19 | 20,714.20 | 2020-06-16 to 2026-12-01 | RES 15-10 (2010-01-07) |
| the giver | DOMINICK AZZINNARI | TUCCI | 1 | 150.00 | 2016-02-12 to 2016-02-12 | DOMINICK AZZINNARI | 14 | 20,472.96 | 2021-02-02 to 2026-12-01 |  |
| the giver | THOMAS J STRUMOLO | TUCCI | 1 | 150.00 | 2016-02-12 to 2016-02-12 | THOMAS STRUMOLO | 20 | 18,380.20 | 2016-02-02 to 2026-07-21 |  |
| giver's employer | LSG CONTRACTORS LLC | SCARPELLI | 2 | 1,000.00 | 2022-10-28 to 2024-04-21 | LSG CONTRACTORS | 2 | 16,800.00 | 2016-02-16 to 2016-06-21 |  |
| the giver | RALPH CARUSO | PETRACCO | 1 | 100.00 | 2011-11-16 to 2011-11-16 | RALPH CARUSO | 8 | 16,054.00 | 2018-06-19 to 2026-10-20 |  |
| giver's employer | MCCARTER ENGLISH,MCCARTER & ENGLISH LLP,MCCARTER… | SCARPELLI | 5 | 700.00 | 2015-11-14 to 2024-04-30 | MCCARTER & ENGLISH; McCARTER & ENGLISH LLP | 2 | 15,731.86 | 2021-02-02 to 2026-03-17 |  |
| giver's employer (similar name) | MINITMAN INDUSTRIES INC | PETRACCO | 1 | 500.00 | 2015-05-15 to 2015-05-15 | MINITMAN IND | 90 | 15,462.25 | 2018-02-06 to 2022-07-05 |  |
| the giver (similar name) | BRUNO & FERRARO | PETRACCO | 1 | 300.00 | 2023-10-19 to 2023-10-19 | BRUNO AND FERRARO ESQUIRES | 4 | 14,271.00 | 2024-02-20 to 2026-12-01 |  |
| the giver | JOHN RHEIN | PETRACCO | 1 | 40.00 | 2010-06-02 to 2010-06-02 | JOHN M. RHEIN; JOHN RHEIN | 9 | 11,576.83 | 2023-11-09 to 2026-12-01 |  |
| giver's employer | PARKWAY AUTO BODY | SCARPELLI | 1 | 500.00 | 2022-10-24 to 2022-10-24 | PARKWAY AUTO BODY | 2 | 11,283.36 | 2016-01-19 to 2018-10-16 |  |
| giver's employer | JIM DANDYS | PETRACCO | 1 | 100.00 | 2016-01-08 to 2016-01-08 | JIM DANDY'S | 11 | 10,986.98 | 2018-08-07 to 2026-09-01 | RES 31-11 (2011-02-15); RES 6-25 (2025-01-07) |
| giver's employer | JIM DANDYS | TUCCI | 1 | 150.00 | 2013-11-27 to 2013-11-27 | JIM DANDY'S | 11 | 10,986.98 | 2018-08-07 to 2026-09-01 | RES 31-11 (2011-02-15); RES 6-25 (2025-01-07) |
| giver's employer | C_ WALTER SEARLE AGENCY | TUCCI | 1 | 750.00 | 2019-02-27 to 2019-02-27 | C. WALTER SEARLE AGENCY | 3 | 10,200.00 | 2017-05-16 to 2018-03-06 | RES 185-10 (2010-07-20); RES 90-11 (2011-04-07); RES 119-13 (2013-05-07); RES 66-15 (2015… |
| the giver (similar name) | NUTLEY RAIDERS BOOSTER CLUB,NUTLEY NJ RAIDERS BOO… | TUCCI | 2 | 1,275.00 | 2023-02-24 to 2024-03-21 | NUTLEY RAIDERS BOOSTER | 1 | 9,750.00 | 2017-02-07 to 2017-02-07 | RES 227-16 (2016-09-20); RES 345-19 (2019-12-31) |
| the giver | SANDRA CARELLA | PETRACCO | 1 | 80.00 | 2013-03-14 to 2013-03-14 | SANDRA CARELLA | 38 | 7,619.98 | 2016-03-15 to 2026-12-01 |  |
| the giver | DOMINIC FERRY | SCARPELLI | 1 | 450.00 | 2012-04-30 to 2012-04-30 | DOMINIC FERRY; DOMINIC FERRY . | 20 | 7,110.12 | 2016-06-08 to 2024-08-20 | RES 159-18 (2018-06-19); RES 224-25 (2025-09-02) |
| the giver | JOHN T BARRY | EVANS | 3 | 620.00 | 2011-09-26 to 2012-04-16 | JOHN BARRY; JOHN T. BARRY | 4 | 7,071.68 | 2016-06-08 to 2017-06-08 | RES 42-18 (2018-02-06) |
| the giver | GERARD GREEN | PETRACCO | 2 | 500.00 | 2024-04-04 to 2025-09-27 | GERARD GREEN | 9 | 6,827.39 | 2018-11-20 to 2026-06-04 |  |
| the giver | ANGELO FERRARA | PETRACCO | 1 | 500.00 | 2011-11-16 to 2011-11-16 | ANGELO FERRARA | 5 | 6,332.40 | 2016-01-19 to 2018-01-16 |  |
| the giver | PAT CUSTODE | KELLY | 2 | 400.00 | 2016-02-07 to 2016-02-09 | PAT CUSTODE | 2 | 6,330.00 | 2019-07-02 to 2019-07-02 |  |
| the giver | PAT CUSTODE | PETRACCO | 2 | 540.00 | 2010-06-02 to 2019-11-01 | PAT CUSTODE | 2 | 6,330.00 | 2019-07-02 to 2019-07-02 |  |
| the giver | MEREDITH BLANK | KELLY | 1 | 75.00 | 2023-10-13 to 2023-10-13 | MEREDITH BLANK | 44 | 6,128.12 | 2016-04-05 to 2026-08-18 | RES 168-15 (2015-06-02); RES 96-19 (2019-04-02); RES 145-25 (2025-06-17); RES 289-26 (202… |
| giver's employer | ACCENT GROUP | PETRACCO | 1 | 1,500.00 | 2012-02-23 to 2012-02-23 | THE ACCENT GROUP | 2 | 5,975.00 | 2016-12-06 to 2026-08-18 |  |
| the giver | ACCENT GROUP INC | TUCCI | 1 | 1,000.00 | 2012-02-17 to 2012-02-17 | THE ACCENT GROUP | 2 | 5,975.00 | 2016-12-06 to 2026-08-18 |  |
| the giver | DENNIS P KIRK,DENNIS KIRK | TUCCI | 3 | 1,500.00 | 2011-11-23 to 2016-02-04 | DENNIS KIRK | 7 | 5,971.80 | 2016-01-19 to 2018-12-18 |  |
| the giver | WILLIAM CASSIDY | PETRACCO | 1 | 250.00 | 2025-11-26 to 2025-11-26 | WILLIAM CASSIDY | 14 | 5,820.19 | 2018-11-07 to 2025-08-05 | RES 56-19 (2019-02-19); RES 83-23 (2023-03-21) |
| the giver | JOSEPH J PIRO | TUCCI | 1 | 500.00 | 2016-05-04 to 2016-05-04 | JOSEPH PIRO | 2 | 5,460.87 | 2016-02-16 to 2025-12-16 |  |
| the giver | SALVATORE FERRARO | SCARPELLI | 1 | 225.00 | 2012-04-30 to 2012-04-30 | SALVATORE FERRARO | 34 | 5,319.79 | 2016-01-19 to 2026-07-07 | RES 35-13 (2013-02-05); RES 32-15 (2015-02-03); RES 42-17 (2017-02-07); RES 108-18 (2018-… |
| the giver | PAUL CAFONE | PETRACCO | 1 | 100.00 | 2025-09-16 to 2025-09-16 | PAU.LCAFONE; PAUL CAFONE; PAULCAFONE; PAULCAFONE I | 35 | 4,558.44 | 2016-02-02 to 2026-05-05 | RES 237-21 (2021-09-21) |
| the giver | GABRIELLA COSTA | TUCCI | 1 | 150.00 | 2016-02-12 to 2016-02-12 | GABRIELLA COSTA | 3 | 4,222.64 | 2021-05-18 to 2025-08-05 |  |
| the giver | MARK STROBER | PETRACCO | 2 | 250.00 | 2024-03-28 to 2025-09-27 | MARK STROBER | 5 | 3,738.65 | 2022-06-07 to 2025-08-05 |  |
| giver's employer | DANA AUTOMOTIVE INC. | PETRACCO | 1 | 250.00 | 2023-10-19 to 2023-10-19 | DANA AUTOMOTIVE | 3 | 3,618.00 | 2020-12-01 to 2021-05-04 |  |
| the giver | LINDA DIACHEYSN | PETRACCO | 1 | 100.00 | 2023-10-19 to 2023-10-19 | LINDA DIACHEYSN | 10 | 3,533.31 | 2016-10-18 to 2025-08-05 |  |
| the giver | THOMAS P BINI | TUCCI | 2 | 350.00 | 2017-11-02 to 2019-02-27 | THOMAS BINI | 1 | 3,000.00 | 2021-08-03 to 2021-08-03 | RES 152-21 (2021-06-15) |
| the giver | PAUL GESUALDO | PETRACCO | 1 | 100.00 | 2025-10-30 to 2025-10-30 | PAUL GESUALDO | 3 | 2,882.40 | 2025-06-03 to 2026-06-04 |  |
| the giver | PAUL GESUALDO | SCARPELLI | 4 | 575.00 | 2012-04-13 to 2024-04-30 | PAUL GESUALDO | 3 | 2,882.40 | 2025-06-03 to 2026-06-04 |  |
| the giver | MAURIZIO FERRARO | SCARPELLI | 2 | 300.00 | 2015-06-15 to 2015-11-14 | MAURIZIO FERRARO | 1 | 2,829.63 | 2018-07-03 to 2018-07-03 |  |
| the giver | ADAM JERNICK | PETRACCO | 1 | 55.00 | 2013-03-14 to 2013-03-14 | ADAM JERNICK | 6 | 2,618.17 | 2017-06-20 to 2025-08-05 |  |
| the giver | FRANK FERRY | SCARPELLI | 1 | 150.00 | 2016-04-12 to 2016-04-12 | FRANK FERRY | 4 | 2,582.20 | 2016-06-21 to 2017-12-19 | RES 215-10 (2010-08-17) |
| giver's employer | KENNEDY TILE | TUCCI | 1 | 300.00 | 2024-03-21 to 2024-03-21 | KENNEDY TILE | 1 | 2,300.00 | 2017-08-15 to 2017-08-15 |  |
| giver's employer (similar name) | RALPHS PIZZA | PETRACCO | 2 | 540.00 | 2010-06-02 to 2019-11-01 | RALPHS PIZZARIA | 2 | 2,128.00 | 2016-06-08 to 2017-05-02 |  |
| the giver | ANGELO JONES | TUCCI | 1 | 75.00 | 2015-02-13 to 2015-02-13 | ANGELO JONES | 1 | 2,036.53 | 2025-08-05 to 2025-08-05 |  |
| the giver | FRED KINGSTON | PETRACCO | 1 | 180.00 | 2010-06-02 to 2010-06-02 | FRED KINGSTON | 3 | 1,888.20 | 2016-01-19 to 2016-12-06 |  |
| the giver | GELTRUDE & COMPANY,GELTRUDE & CO | EVANS | 2 | 750.00 | 2016-02-09 to 2024-03-26 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| giver's employer | GELTRUDE & CO LLC | EVANS | 3 | 900.00 | 2010-05-20 to 2012-05-02 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| giver's employer | GELTRUDE & COMPANY,GELTRUDE & CO | KELLY | 3 | 3,000.00 | 2014-09-17 to 2023-05-22 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| the giver | GELTRUDE & CO | PETRACCO | 1 | 500.00 | 2023-10-19 to 2023-10-19 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| giver's employer | GELTRUDE & CO., LLC | SCARPELLI | 1 | 500.00 | 2024-04-21 to 2024-04-21 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| giver's employer | GELTRUDE AND CO LLC,GELTRUDE & CO LLC | TUCCI | 2 | 750.00 | 2016-02-12 to 2024-03-21 | GELTRUDE & CO; GELTRUDE & COMPANY, LLC | 3 | 1,867.29 | 2017-03-21 to 2019-07-16 | RES 154-20 (2020-07-09); RES 162-20 (2020-07-21) |
| giver's employer | ATLANTIC SCALE COMPANY INC. | PETRACCO | 3 | 550.00 | 2023-10-19 to 2025-09-25 | ATLANTIC SCALE CO | 5 | 1,794.00 | 2021-08-17 to 2025-10-21 |  |
| giver's employer | ATLANTIC SCALE | TUCCI | 1 | 75.00 | 2015-02-13 to 2015-02-13 | ATLANTIC SCALE CO | 5 | 1,794.00 | 2021-08-17 to 2025-10-21 |  |
| the giver | CATHERINE KELLY | PETRACCO | 2 | 300.00 | 2024-04-04 to 2025-10-29 | CATHERINE KELLY | 1 | 1,779.75 | 2025-08-05 to 2025-08-05 |  |
| the giver | FRANK GABRIELE | PETRACCO | 1 | 200.00 | 2019-11-01 to 2019-11-01 | FRANK GABRIELE | 1 | 1,666.17 | 2025-08-05 to 2025-08-05 |  |
| the giver | FRANK GABRIELE | TUCCI | 1 | 500.00 | 2011-11-23 to 2011-11-23 | FRANK GABRIELE | 1 | 1,666.17 | 2025-08-05 to 2025-08-05 |  |
| giver's employer | FRANK GABRIELE | TUCCI | 1 | 500.00 | 2011-11-23 to 2011-11-23 | FRANK GABRIELE | 1 | 1,666.17 | 2025-08-05 to 2025-08-05 |  |
| the giver | JASON KIRK | TUCCI | 2 | 550.00 | 2019-02-27 to 2024-03-21 | JASON KIRK | 14 | 1,619.78 | 2016-12-06 to 2026-05-05 |  |
| the giver | LOUIS MALFITANO | TUCCI | 1 | 500.00 | 2019-02-27 to 2019-02-27 | LOUIS E MALFITANO | 1 | 1,570.69 | 2025-08-05 to 2025-08-05 |  |
| the giver | ANTHONY SANTORO | PETRACCO | 4 | 750.00 | 2018-01-12 to 2025-10-03 | ANTHONY SANTORO | 13 | 1,358.04 | 2018-02-20 to 2025-05-06 | RES 297-25 (2025-11-05) |
| the giver | LAURIE COOPER | PETRACCO | 1 | 50.00 | 2012-02-23 to 2012-02-23 | LAURIE COOPER | 8 | 1,345.00 | 2019-12-03 to 2026-01-06 |  |
| the giver | DANIEL THUMM | PETRACCO | 2 | 300.00 | 2024-03-28 to 2025-09-26 | DANIEL J THUMM | 1 | 1,342.57 | 2025-08-05 to 2025-08-05 |  |
| the giver | CARL THUNELL | PETRACCO | 1 | 60.00 | 2010-06-02 to 2010-06-02 | CARL THUNELL | 10 | 1,323.93 | 2016-12-20 to 2026-05-19 |  |
| the giver | JUSTIN SZABLICKI | PETRACCO | 1 | 75.00 | 2019-11-01 to 2019-11-01 | JUSTIN SZABLICKI | 1 | 1,220.61 | 2025-08-05 to 2025-08-05 |  |
| the giver | ANTHONY SANTASIERI | SCARPELLI | 1 | 450.00 | 2016-05-22 to 2016-05-22 | ANTHONY SANTASIERI | 7 | 1,182.88 | 2022-08-16 to 2026-01-20 |  |
| giver's employer (similar name) | TURN OUT FIRE AND SAFETY | TUCCI | 1 | 200.00 | 2019-02-27 to 2019-02-27 | TURNOUT FIRE & SAFETY 599 .88; TURNOUT FIRE SAFET… | 2 | 1,159.77 | 2016-08-02 to 2016-12-06 |  |
| giver's employer (similar name) | KENNEDY TILE | TUCCI | 1 | 300.00 | 2024-03-21 to 2024-03-21 | KENNEDY TILE & MARBLE | 1 | 1,000.00 | 2017-05-16 to 2017-05-16 |  |
| the giver | LINDA HAMILTON | TUCCI | 1 | 150.00 | 2016-02-04 to 2016-02-04 | LINDA HAMILTON | 4 | 934.53 | 2020-07-09 to 2022-11-14 |  |
| the giver | DANIEL JACOBY | KELLY | 1 | 75.00 | 2023-10-23 to 2023-10-23 | DANIEL JACOBY | 6 | 819.19 | 2019-11-18 to 2024-04-16 | RES 387-15 (2015-12-31) |
| the giver | JOSEPH CAPASSO | PETRACCO | 1 | 100.00 | 2024-04-04 to 2024-04-04 | JOSEPH CAPASSO | 1 | 750.00 | 2024-02-20 to 2024-02-20 |  |
| the giver (similar name) | VIOLA BROTHERS INC | PETRACCO | 1 | 2,500.00 | 2016-03-15 to 2016-03-15 | VIOLA BROTHER | 3 | 709.28 | 2017-06-08 to 2017-06-20 |  |
| the giver | N. AMERICAN EAGLE CONSTRUCTION, LLC | EVANS | 1 | 2,600.00 | 2024-02-20 to 2024-02-20 | N.AMERICAN EAGLE CONSTRUCTION | 2 | 704.00 | 2019-05-21 to 2023-06-08 | RES 186-17 (2017-09-05); RES 187-17 (2017-09-05); RES 188-17 (2017-09-05); RES 203-17 (20… |
| the giver (similar name) | TURN OUT UNIFORMS, INC | PETRACCO | 1 | 200.00 | 2025-10-02 to 2025-10-02 | TURNOUT UNIFORM; TURNOUT UNIFORMS 170.SOi; TURNOU… | 5 | 694.93 | 2016-02-16 to 2016-07-19 | RES 136-10 (2010-05-18); RES 156-11 (2011-07-19); RES 133-12 (2012-05-15); RES 141-13 (20… |
| giver's employer (similar name) | TURN OUT UNIFORMS | TUCCI | 1 | 250.00 | 2016-02-12 to 2016-02-12 | TURNOUT UNIFORM; TURNOUT UNIFORMS 170.SOi; TURNOU… | 5 | 694.93 | 2016-02-16 to 2016-07-19 | RES 136-10 (2010-05-18); RES 156-11 (2011-07-19); RES 133-12 (2012-05-15); RES 141-13 (20… |
| the giver | ERIC STABINSKI | PETRACCO | 1 | 100.00 | 2025-10-01 to 2025-10-01 | ERIC STABINSKI | 1 | 647.28 | 2025-08-05 to 2025-08-05 |  |
| the giver | CORY PILSBURY | TUCCI | 2 | 800.00 | 2015-02-13 to 2016-02-08 | CORY PILSBURY | 1 | 575.50 | 2025-08-05 to 2025-08-05 |  |
| the giver | PATRICIA DAVIS | PETRACCO | 2 | 550.00 | 2024-03-28 to 2025-09-26 | PATRICIA DAVIS | 5 | 544.50 | 2016-11-01 to 2019-05-07 |  |
| the giver | PATRICIA DAVIS | SCARPELLI | 2 | 1,050.00 | 2016-03-11 to 2024-04-30 | PATRICIA DAVIS | 5 | 544.50 | 2016-11-01 to 2019-05-07 |  |
| the giver | DREW MCQUADE | PETRACCO | 2 | 140.00 | 2016-01-08 to 2019-11-01 | DREW MCQUADE | 2 | 511.33 | 2022-02-01 to 2025-08-05 |  |
| the giver | MATT FARRUGGIA | PETRACCO | 1 | 55.00 | 2013-03-14 to 2013-03-14 | MATT FARRUGGIA | 2 | 475.00 | 2016-12-06 to 2017-12-05 |  |
| the giver | DAVID AMATO | PETRACCO | 1 | 100.00 | 2024-03-28 to 2024-03-28 | DAVID AMATO | 1 | 468.61 | 2024-09-03 to 2024-09-03 |  |
| the giver | NUTLEY SHOP RITE | PETRACCO | 4 | 3,700.00 | 2013-03-14 to 2025-09-18 | NUTLEY SHOPRITE | 4 | 462.00 | 2016-11-01 to 2017-09-19 | RES 6-25 (2025-01-07) |
| giver's employer | NUTLEY SHOPRITE | PETRACCO | 1 | 200.00 | 2023-10-19 to 2023-10-19 | NUTLEY SHOPRITE | 4 | 462.00 | 2016-11-01 to 2017-09-19 | RES 6-25 (2025-01-07) |
| the giver | NUTLEY SHOPRITE INC | TUCCI | 1 | 300.00 | 2019-02-27 to 2019-02-27 | NUTLEY SHOPRITE | 4 | 462.00 | 2016-11-01 to 2017-09-19 | RES 6-25 (2025-01-07) |
| the giver | THOMAS J EVANS,THOMAS EVANS | EVANS | 7 | 23,400.00 | 2009-05-19 to 2020-04-16 | THOMAS EVANS; THOMAS J. EVANS | 7 | 454.55 | 2016-10-04 to 2025-12-02 | RES 244-14 (2014-10-07); RES 127-16 (2016-05-17); RES 132-16 (2016-05-17); RES 84-20 (202… |
| the giver | JUAN ECHEVARRIA | PETRACCO | 1 | 450.00 | 2010-10-20 to 2010-10-20 | JUAN F. ECHEVARRIA | 2 | 450.56 | 2022-08-16 to 2025-06-17 |  |
| the giver | THOMAS MELILLO | PETRACCO | 1 | 100.00 | 2024-04-04 to 2024-04-04 | THOMAS MELILLO | 3 | 356.74 | 2018-12-04 to 2021-02-02 |  |
| the giver | NUTLEY JR RAIDERS BOOSTER CLUB | TUCCI | 2 | 1,500.00 | 2023-02-24 to 2024-03-21 | NUTLEY JR RAIDERS BOOSTER CLUB | 1 | 345.21 | 2017-03-21 to 2017-03-21 | RES 227-16 (2016-09-20); RES 345-19 (2019-12-31) |
| the giver | JOSEPH CIFELLI | SCARPELLI | 2 | 175.00 | 2016-03-12 to 2016-04-12 | JOSEPH CIFELLI | 1 | 344.79 | 2025-08-05 to 2025-08-05 |  |
| the giver (similar name) | NUTLEY SHOP RITE | PETRACCO | 4 | 3,700.00 | 2013-03-14 to 2025-09-18 | NUTLEY SHOPRITE 340.0S | 1 | 340.05 | 2016-06-08 to 2016-06-08 |  |
| giver's employer (similar name) | NUTLEY SHOPRITE | PETRACCO | 1 | 200.00 | 2023-10-19 to 2023-10-19 | NUTLEY SHOPRITE 340.0S | 1 | 340.05 | 2016-06-08 to 2016-06-08 |  |
| the giver (similar name) | NUTLEY SHOPRITE INC | TUCCI | 1 | 300.00 | 2019-02-27 to 2019-02-27 | NUTLEY SHOPRITE 340.0S | 1 | 340.05 | 2016-06-08 to 2016-06-08 |  |
| the giver (similar name) | LANDSCAPE TECHNIQUES | KELLY | 3 | 1,130.00 | 2014-09-17 to 2024-02-08 | LANDSCAPE TECH | 1 | 277.34 | 2017-12-05 to 2017-12-05 |  |
| the giver | LOUIS MIRRO | PETRACCO | 1 | 50.00 | 2011-11-16 to 2011-11-16 | LOUIS MIRRO | 1 | 250.00 | 2017-04-18 to 2017-04-18 |  |
| the giver | ALAN NARDIELLO | PETRACCO | 1 | 100.00 | 2019-11-01 to 2019-11-01 | ALAN NARDIELLO | 1 | 248.00 | 2021-08-17 to 2021-08-17 |  |
| the giver | THOMAS SPOSATO | KELLY | 1 | 250.00 | 2024-03-02 to 2024-03-02 | THOMAS SPOSATO | 3 | 205.00 | 2021-12-07 to 2023-11-21 |  |
| the giver | DANIEL SCHETTINO | PETRACCO | 1 | 200.00 | 2024-04-04 to 2024-04-04 | DANIEL SCHETTINO | 1 | 200.49 | 2025-07-15 to 2025-07-15 |  |
| the giver | DANIELLE FERRARO | SCARPELLI | 1 | 200.00 | 2015-11-09 to 2015-11-09 | DANIELLE FERRARO | 1 | 200.00 | 2017-11-21 to 2017-11-21 |  |
| the giver | JOSEPH HAINES | TUCCI | 1 | 250.00 | 2024-03-21 to 2024-03-21 | JOSEPH HAINES | 1 | 190.50 | 2024-02-20 to 2024-02-20 |  |
| giver's employer (similar name) | COLDWELL BANKER FRANKLIN REALTY | PETRACCO | 1 | 200.00 | 2024-03-28 to 2024-03-28 | COLDWELL BANKER | 1 | 164.24 | 2017-10-03 to 2017-10-03 |  |
| the giver | DIANA MCGOVERN | SCARPELLI | 1 | 250.00 | 2022-10-19 to 2022-10-19 | DIANA MCGOVERN | 1 | 153.54 | 2025-08-05 to 2025-08-05 |  |
| the giver | LAUREN VITIELLO-FAZIO | TUCCI | 1 | 75.00 | 2015-02-13 to 2015-02-13 | LAUREN VITIELLO FAZIO; LAUREN VITIELLO-FAZIO | 2 | 133.97 | 2016-04-05 to 2019-08-20 |  |
| the giver (similar name) | NUTLEY PARK SHOPRITE,NUTLEY PARK SHOPRITE INC | EVANS | 2 | 1,500.00 | 2010-05-20 to 2024-02-20 | NUTLEY PARK SHOPRITE 129 .69 | 1 | 129.69 | 2017-04-04 to 2017-04-04 |  |
| the giver (similar name) | NUTLEY PARK SHOPRITE INC,NUTLEY PARK SHOP RITE INC | KELLY | 2 | 1,000.00 | 2023-06-12 to 2023-10-16 | NUTLEY PARK SHOPRITE 129 .69 | 1 | 129.69 | 2017-04-04 to 2017-04-04 |  |
| the giver (similar name) | NUTLEY PARK SHOP RITE INC | PETRACCO | 1 | 1,000.00 | 2024-04-04 to 2024-04-04 | NUTLEY PARK SHOPRITE 129 .69 | 1 | 129.69 | 2017-04-04 to 2017-04-04 |  |
| giver's employer (similar name) | NUTLEY PARK SHOPRITE | SCARPELLI | 1 | 1,000.00 | 2024-04-21 to 2024-04-21 | NUTLEY PARK SHOPRITE 129 .69 | 1 | 129.69 | 2017-04-04 to 2017-04-04 |  |
| the giver (similar name) | NUTLEY PARK SHOPRITE INC | TUCCI | 3 | 5,300.00 | 2016-02-04 to 2024-03-21 | NUTLEY PARK SHOPRITE 129 .69 | 1 | 129.69 | 2017-04-04 to 2017-04-04 |  |
| the giver (similar name) | NUTLEY JR RAIDERS BOOSTER CLUB | TUCCI | 2 | 1,500.00 | 2023-02-24 to 2024-03-21 | NUTLEY JR.RAIDERS BOOSTER | 1 | 125.00 | 2016-03-01 to 2016-03-01 | RES 227-16 (2016-09-20); RES 345-19 (2019-12-31) |
| the giver | DANA MELILLO | PETRACCO | 3 | 265.00 | 2011-11-16 to 2015-05-08 | DANA MELILLO | 1 | 114.77 | 2023-12-05 to 2023-12-05 |  |
| the giver | GARY MORGAN | PETRACCO | 1 | 100.00 | 2024-03-28 to 2024-03-28 | GARY MORGAN | 1 | 93.59 | 2026-04-07 to 2026-04-07 |  |
| the giver | JOHN GIZZO | EVANS | 1 | 1,200.00 | 2012-05-01 to 2012-05-01 | JOHN I GIZZO ESQ | 1 | 79.34 | 2025-08-05 to 2025-08-05 |  |
| giver's employer | JOHN GIZZO ESQ | EVANS | 1 | 1,200.00 | 2012-05-01 to 2012-05-01 | JOHN I GIZZO ESQ | 1 | 79.34 | 2025-08-05 to 2025-08-05 |  |
| the giver | CARMINE COFONE | PETRACCO | 1 | 65.00 | 2016-01-08 to 2016-01-08 | CARMINE COFONE | 1 | 78.61 | 2025-08-05 to 2025-08-05 |  |
| giver's employer (similar name) | NUTLEY HIGH SCHOOL | PETRACCO | 1 | 360.00 | 2010-06-02 to 2010-06-02 | NUTLEY HIGH SCHOOL PTO | 1 | 60.00 | 2020-06-16 to 2020-06-16 | RES 131-20 (2020-06-04) |
| the giver | THERESA VINCI | TUCCI | 1 | 150.00 | 2019-02-27 to 2019-02-27 | THERESA VINCI | 1 | 58.64 | 2024-05-21 to 2024-05-21 |  |
| the giver | THOMAS D'ELIA | PETRACCO | 1 | 200.00 | 2024-03-28 to 2024-03-28 | THOMAS DELIA | 1 | 56.34 | 2020-02-04 to 2020-02-04 |  |
| the giver | ROBYN ZITOLA | SCARPELLI | 1 | 150.00 | 2012-04-13 to 2012-04-13 | ROBYN ZITOLA | 1 | 37.72 | 2023-12-19 to 2023-12-19 |  |
| the giver | WILLIAM VONROTH | PETRACCO | 1 | 500.00 | 2025-09-16 to 2025-09-16 | WILLIAM VONROTH | 1 | 33.56 | 2017-03-21 to 2017-03-21 |  |
| the giver | ROBERT HARBISON | PETRACCO | 1 | 360.00 | 2010-06-02 to 2010-06-02 | ROBERT HARBISON | 1 | 21.91 | 2019-08-20 to 2019-08-20 |  |
| the giver | THOMAS MCENERY | TUCCI | 1 | 150.00 | 2015-01-28 to 2015-01-28 | THOMAS N. MCENERY | 1 | 21.91 | 2019-08-20 to 2019-08-20 |  |


(159 matches; a match on a person's name alone doesn't show it is the same person.) The full table is in `reports/campaign_vendor_matches.csv`.


**Timing to check: 32 gifts made within 365 days before a resolution naming the same payee, or during the term a non-fair-and-open award states**, while the recipient sat on the Board. 20 of these rows pair a gift with a contract, an extension, an agreement or a change order; the other 12 pair it with a resolution that only names the same person (an appointment, a budget introduction, a designation or a tax exemption) and are not contract matches (corrected 2026-12-29: the column 'Resolution is a contract' was added). N.J.S.A. 19:44A-20.5 (current text, as amended by P.L.2023, c.30) says a municipality "shall not enter into a contract having an anticipated value in excess of $17,500 ... with a business entity, except a contract that is awarded pursuant to a fair and open process, if, during the preceding one-year period, that business entity has made a contribution that is reportable by the recipient ... to any candidate committee of any person serving in an elective public office of that municipality when the contract is awarded"; and such a business entity "shall not make such a contribution ... during the term of that contract". N.J.S.A. 19:44A-20.6 counts a gift by "any person or other business entity having an interest therein" as the firm's own (20.7: an interest is more than 10%), and 19:44A-20.8 requires the Township, before a non-fair-and-open award, to obtain "a written certification that it has not made a contribution that would bar the award" (that certification is in the Clerk's files, not online). From late 2018 through 2022 the Township's own Ordinance 3403 also applied: "The monetary thresholds of this Ordinance are: (i) a maximum of $300 per calendar year each for any purpose to any candidate or candidate committee for mayor or governing body" (`2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf` p.4); Ordinance 3539 records that state law superseded it: "the Act repeals local authority to impose more restrictive pay-to-play provisions than those in State Law, retroactive to January 1, 2023; and WHEREAS, the Act supersedes the Townships Ordinance No. 3403" (`2023-12-19_ordinance_BOC_Ord_3539_Intro_5d81f3.pdf` p.1).

What this table cannot show: whether the giver is legally the same business entity as the payee; for employees, whether they held an interest of more than 10% (only then does 19:44A-20.6 count the gift as the firm's; Ordinance 3403 also counted partners and officers, 2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf p.2); the contract's certified value; whether a gift ELEC lists was "reportable" in the statute's sense; and whether a contract not described as "non-fair and open" was publicly bid. Returned gifts appear in ELEC's data as negative amounts; the export has 1. Contracts before 2023 fall under the earlier text of the statute, which is not stored here. Only ELEC can decide a violation (N.J.S.A. 19:44A-20.10 and 20.11 set the penalties). **None of this is a finding that a law was broken.**

| Gift date | When | Giver is | Name in ELEC | Amount ($) | To | Resolution | Adopted | Resolution (agenda description) | Agenda says | Resolution is a contract | Rules in force | Sheet row |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012-04-30 | 281 days before | the giver | SALVATORE FERRARO | 225.00 | SCARPELLI | RES 35-13 | 2013-02-05 | Endorse the 2012 Submission of the Municipal Recycling Tonnage Grant Application/Designate Salvatore Ferraro,… | not stated | no | state law | 947 |
| 2015-08-19 | 272 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 2,500.00 | EVANS | RES 127-16 | 2016-05-17 | Appointments Newly Elected Members of the Governing Body / Thomas J. Evans | not stated | no | state law | 230 |
| 2015-08-19 | 272 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 2,500.00 | EVANS | RES 127-16 | 2016-05-17 | Appointments Newly Elected Members of the Governing Body / Thomas J. Evans | not stated | no | state law | 232 |
| 2015-08-19 | 272 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 2,500.00 | EVANS | RES 132-16 | 2016-05-17 | Department of Revenue & Finance (Commissioner Thomas J. Evans) | not stated | no | state law | 230 |
| 2015-08-19 | 272 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 2,500.00 | EVANS | RES 132-16 | 2016-05-17 | Department of Revenue & Finance (Commissioner Thomas J. Evans) | not stated | no | state law | 232 |
| 2016-02-12 | 95 days before | an employee of | TURN OUT UNIFORMS | 250.00 | TUCCI | RES 146-16 | 2016-05-17 | Authorized to Award a Contract to Turnout Uniforms, 195 Paterson Avenue, Little Falls, NJ 07424 for Police, D… | not stated | yes | state law | 1115 |
| 2016-03-11 | 130 days before | an employee of | VERIZON | 250.00 | SCARPELLI | RES 184-16 | 2016-07-19 | Verizon Wireless Agreement to Jointly Use Poles Erected by Parties within the Public Right-of-Way in the Town… | not stated | yes | state law | 910 |
| 2016-03-11 | 312 days before | an employee of | VERIZON | 250.00 | SCARPELLI | RES 27-17 | 2017-01-17 | Award Bid for Park Avenue Monopole Co-Location Lease / New York SMSA, LP dba Verizon Wireless, One Verizon Wa… | bid | yes | state law | 910 |
| 2019-02-27 | 253 days before | an employee of | C_ WALTER SEARLE AGENCY | 750.00 | TUCCI | RES 263-19 | 2019-11-07 | Award a contract through a fair and open process for specialized professional services for Insurance Accident… | fair and open | yes | Ord. 3403 and state law | 1088 |
| 2019-02-27 | 253 days before | an employee of | C_ WALTER SEARLE AGENCY | 750.00 | TUCCI | RES 267-19 | 2019-11-07 | Award a contract through a fair and open process for specialized professional services for a Consultant and R… | fair and open | yes | Ord. 3403 and state law | 1088 |
| 2020-02-27 | 68 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 5,000.00 | EVANS | RES 84-20 | 2020-05-05 | 2020 BUDGET INTRODUCTION / COMMISSIONER THOMAS J. EVANS | not stated | no | Ord. 3403 and state law | 202 |
| 2020-04-16 | 19 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 10,000.00 | EVANS | RES 84-20 | 2020-05-05 | 2020 BUDGET INTRODUCTION / COMMISSIONER THOMAS J. EVANS | not stated | no | Ord. 3403 and state law | 201 |
| 2020-02-27 | 82 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 5,000.00 | EVANS | RES 92-20 | 2020-05-19 | Appointments of Newly Elected Members of the Governing Body / Thomas J. Evans | not stated | no | Ord. 3403 and state law | 202 |
| 2020-02-27 | 82 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 5,000.00 | EVANS | RES 97-20 | 2020-05-19 | Department of Revenue & Finance / Commissioner Thomas J. Evans | not stated | no | Ord. 3403 and state law | 202 |
| 2020-04-16 | 33 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 10,000.00 | EVANS | RES 92-20 | 2020-05-19 | Appointments of Newly Elected Members of the Governing Body / Thomas J. Evans | not stated | no | Ord. 3403 and state law | 201 |
| 2020-04-16 | 33 days before | the giver | THOMAS J EVANS,THOMAS EVANS | 10,000.00 | EVANS | RES 97-20 | 2020-05-19 | Department of Revenue & Finance / Commissioner Thomas J. Evans | not stated | no | Ord. 3403 and state law | 201 |
| 2023-10-19 | during the stated term (2022-12-01 to 2023-12-31) | the giver | ANTONELLI KANTOR RIVERA | 300.00 | PETRACCO | RES 350-22 | 2022-12-06 | Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/ Antonelli, Kantor, Rivera (AK… | non-fair and open | yes | Ord. 3403 and state law | 301 |
| 2024-06-04 | during the stated term (2023-11-20 to 2024-11-19) | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 296-23 | 2023-11-21 | Award of Non-Fair and Open Professional Services Contract / Law Firm of O'Toole Scrivo / Outside Counsel to p… | non-fair and open | yes | state law | 971 |
| 2024-06-04 | during the stated term (2023-11-20 to 2024-11-19) | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 296-23 | 2023-11-21 | Award of Non-Fair and Open Professional Services Contract / Law Firm of O'Toole Scrivo / Outside Counsel to p… | non-fair and open | yes | state law | 972 |
| 2023-10-19 | 47 days before | the giver | ANTONELLI KANTOR RIVERA | 300.00 | PETRACCO | RES 304-23 | 2023-12-05 | Change Order No. 1 / Antonelli, Kantor and Rivera, 354 Eisenhower Parkway, Suite 1000 Livingston, New Jersey… | not stated | yes | state law | 301 |
| 2023-10-19 | 47 days before | the giver | ANTONELLI KANTOR RIVERA | 300.00 | PETRACCO | RES 305-23 | 2023-12-05 | Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/ Antonelli, Kantor, Rivera (AK… | non-fair and open | yes | state law | 301 |
| 2024-04-04 | during the stated term (2023-12-01 to 2024-12-31) | the giver | ANTONELLI KANTOR RIVERA | 1,000.00 | PETRACCO | RES 305-23 | 2023-12-05 | Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/ Antonelli, Kantor, Rivera (AK… | non-fair and open | yes | state law | 316 |
| 2024-06-04 | 77 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 214-24 | 2024-08-20 | Change Order No. 1 / O'Toole Scrivo Legal Services / Total: $25,000.00 | not stated | yes | state law | 971 |
| 2024-06-04 | 77 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 214-24 | 2024-08-20 | Change Order No. 1 / O'Toole Scrivo Legal Services / Total: $25,000.00 | not stated | yes | state law | 972 |
| 2023-10-19 | 362 days before | the giver | ANTONELLI KANTOR RIVERA | 300.00 | PETRACCO | RES 294-24 | 2024-10-15 | Award of non-fair and open contract for labor counsel / Antonelli, Kantor and Rivera / Term: January 1, 2025… | non-fair and open | yes | state law | 301 |
| 2024-04-04 | 194 days before | the giver | ANTONELLI KANTOR RIVERA | 1,000.00 | PETRACCO | RES 294-24 | 2024-10-15 | Award of non-fair and open contract for labor counsel / Antonelli, Kantor and Rivera / Term: January 1, 2025… | non-fair and open | yes | state law | 316 |
| 2024-06-04 | 182 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 361-24 | 2024-12-03 | Award of Professional Services Contract / Law Firm of O'Toole Scrivo / Outside Counsel to provide consultatio… | not stated | yes | state law | 971 |
| 2024-06-04 | 182 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 361-24 | 2024-12-03 | Award of Professional Services Contract / Law Firm of O'Toole Scrivo / Outside Counsel to provide consultatio… | not stated | yes | state law | 972 |
| 2024-06-04 | 217 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 8-25 | 2025-01-07 | Award of Professional Services contract to Joseph McGlone, Esq., of the Law Firm of O'Toole Scrivo, LLC / Mun… | not stated | yes | state law | 971 |
| 2024-06-04 | 217 days before | an employee of | OTOOLE SCRIVO LLC,O'TOOLE SCRIVO | 1,000.00 | TUCCI | RES 8-25 | 2025-01-07 | Award of Professional Services contract to Joseph McGlone, Esq., of the Law Firm of O'Toole Scrivo, LLC / Mun… | not stated | yes | state law | 972 |
| 2025-10-03 | 33 days before | the giver | ANTHONY SANTORO | 100.00 | PETRACCO | RES 297-25 | 2025-11-05 | Grant 100% exemption from payment of property taxes to Anthony Santoro from October 16, 2025 and all subseque… | not stated | no | state law | 448 |
| 2025-10-02 | 110 days before | the giver | TURN OUT UNIFORMS, INC | 200.00 | PETRACCO | RES 11-26 | 2026-01-20 | Award of a contract extension to Turnout Uniforms / Police, Dispatchers and Crossing Guard Uniforms and Equip… | not stated | yes | state law | 292 |


### 6.9 The Township's annual audits: what the auditor recommended

Audits on the Township's "Budget and Financial Documents" page: **17** (2009–2025). Each ends with a "Summary of Recommendations"; below is every item, verbatim, with the page. "NONE" means the auditor listed no recommendation that year. A recommendation is the auditor's finding about the Township's books and procedures.

Areas the auditor raised in more than one year (the heading the auditor gave the item):

| Area (auditor's heading) | Audits that list it | Years |
|---|---|---|
| Municipal Court | 12 | 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020 |
| Water Rents | 9 | 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017 |
| General and Water Utility Capital Funds | 6 | 2012, 2013, 2014, 2015, 2016, 2017 |
| Other Trust Funds | 6 | 2009, 2010, 2011, 2012, 2013, 2014 |
| Segregation of Duties | 6 | 2009, 2010, 2011, 2012, 2013, 2015 |
| General Capital Fund | 4 | 2009, 2010, 2011, 2017 |
| Finance Department | 2 | 2009, 2010 |
| Outside Offices | 2 | 2009, 2010 |
| Payroll Account | 2 | 2011, 2012 |


| Audit year | Item | Recommendation (verbatim) | Source |
|---|---|---|---|
| 2009 | 1 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll function. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 2 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 3 | Finance Department: a. All interfund balances be liquidated on a timely basis and that every effort be made to limit interfund activity in the future. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 4 | Outside Offices: a. In order to strengthen controls over incoming cash receipts, the Board of Health and Police Departments' receipts should be turned over to the cashier's office for deposit within 48 hours. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 5 | General Capital Fund: a. The Township determine whether it is feasible to continue to pursue collection of these grants receivable or whether the receivables should be cancelled. b. All improvement authorizations be reviewed for possible cancellation. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 6 | Tax Collector: a. In order to strengthen controls over incoming cash receipts, the Tax Office collections be deposited within 48 hours of receipt. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 7 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2009 | 8 | Other Trust Funds: a. The billings and collections activity for police special outside duties be fully implemented in accordance with Local Finance Notice 2000-14 and the Township Ordinance be amended to formalize the requirement in accordance with the Local Finance Notice. | `undated_financial_2009_Audit_b42859.pdf` p.144 |
| 2010 | 1 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and general ledger functions. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 2 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The Municipal Court regular and bail account checks outstanding in excess of one year and the Municipal Court regular account bank fees from the current and prior years be reviewed for proper… | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 3 | Finance Department: a. All interfund balances be liquidated on a timely basis and that every effort be made to limit interfund activity in the future. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 4 | Payroll Agency Account: a. A detailed analysis of the activity in the payroll agency account be prepared on a monthly basis. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 5 | Outside Offices: a. In order to strengthen controls over incoming cash receipts, the Recreation, Board of Health and Police Departments' receipts should be turned over to the cashier's office for deposit within 48 hours. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 6 | General Capital Fund: a. The Township determine whether it is feasible to continue to pursue collection of these grants receivable or whether the receivables should be cancelled. b. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 7 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2010 | 8 | Other Trust Funds: a. The billings and collections activity for police special outside duties be fully implemented in accordance with Local Finance Notice 2000-14 and the Township Ordinance be amended to formalize the requirement in accordance with the Local Finance Notice. b. The collections activity for recreation is allocated to the specific general ledger recreation activity accounts for whic… | `undated_financial_2010_Audit_6721c1.pdf` p.148 |
| 2011 | 1 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and general ledger functions. | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2011 | 2 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The Municipal Court regular and bail account checks outstanding in excess of one year and the Municipal Court regular account bank fees from the current and prior years be reviewed for proper… | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2011 | 3 | Payroll Account: a. A detailed analysis of the activity in the payroll agency account be prepared on a monthly basis. b. Greater care is exercised in the calculation of future retroactive payroll payouts. | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2011 | 4 | General Capital Fund: a. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2011 | 5 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2011 | 6 | Other Trust Funds: a. The billings and collections activity for police special outside duties be fully implemented in accordance with Local Finance Notice 2000-14 and the Township Ordinance be amended to formalize the requirement in accordance with the Local Finance Notice. b. The collections activity for recreation be allocated to the specific general ledger recreation activity accounts for whic… | `undated_financial_2011_Audit_dae8db.pdf` p.144 |
| 2012 | 1 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and general ledger functions. | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2012 | 2 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The Municipal Court regular and bail account checks outstanding in excess of one year and the Municipal Court regular account bank fees from the current and prior years be reviewed for proper… | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2012 | 3 | Payroll Account: a. A detailed analysis of the activity in the payroll agency account be prepared on a monthly basis. | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2012 | 4 | General and Water Utility Capital Funds: a. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2012 | 5 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2012 | 6 | Other Trust Funds: a. The collections activity for recreation be allocated to the specific general ledger recreation activity accounts for which the collection is related. | `undated_financial_2012_Audit_c5f3f8.pdf` p.146 |
| 2013 | 1 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and generalledger functions. | `undated_financial_2013_Audit_daea24.pdf` p.148 |
| 2013 | 2 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The Municipal Court bail account checks outstanding in excess of one year and the Municipal Court regular account bank fees from the current year be reviewed for proper disposition. | `undated_financial_2013_Audit_daea24.pdf` p.148 |
| 2013 | 3 | General and Water Utility Capital Funds: a. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2013_Audit_daea24.pdf` p.148 |
| 2013 | 4 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2013_Audit_daea24.pdf` p.148 |
| 2013 | 5 | Other Trust Funds: a. The collections activity for recreation be allocated to the specific general ledger recreation activity accounts for which the collection is related. | `undated_financial_2013_Audit_daea24.pdf` p.148 |
| 2014 | 1 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The Municipal Court bail account bank fees from the current and prior years be reviewed for proper disposition. | `undated_financial_2014_Audit_63f5a5.pdf` p.149 |
| 2014 | 2 | General and Water Utility Capital Funds: a. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2014_Audit_63f5a5.pdf` p.149 |
| 2014 | 3 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2014_Audit_63f5a5.pdf` p.149 |
| 2014 | 4 | Other Trust Funds: a. The collections activity for recreation be allocated to the specific general ledger recreation activity accounts for which the collection is related. 5 Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and general ledger functions. 6 Staffing for Adequate Fire and Emergency Response (SAFER) Gra… | `undated_financial_2014_Audit_63f5a5.pdf` p.149 |
| 2015 | 1 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. | `undated_financial_2015_Audit_1d28e2.pdf` p.156 |
| 2015 | 2 | General and Water Utility Capital Funds: a. All unexpended improvement authorizations be reviewed for possible cancellation. | `undated_financial_2015_Audit_1d28e2.pdf` p.156 |
| 2015 | 3 | Water Rents: a. A V/ater Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2015_Audit_1d28e2.pdf` p.156 |
| 2015 | 4 | Segregation of Duties: a. Consideration be given to providing for a more adequate segregation of duties with respect to the payroll and general ledger functions. | `undated_financial_2015_Audit_1d28e2.pdf` p.156 |
| 2016 | 1 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective ofFtcers and voided. | `undated_financial_2016_Audit_7c8325.pdf` p.156 |
| 2016 | 2 | General and Water Utility Capital Funds: a. All older unexpended improvement authorizations continue to be reviewed for possible cancellation. | `undated_financial_2016_Audit_7c8325.pdf` p.156 |
| 2016 | 3 | Water Rents a. A Water Utility Collector be appointed and all water billing adjustrnents be approvedt by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2016_Audit_7c8325.pdf` p.156 |
| 2017 | 1 | Municipal Court: a. The process of reviewing all assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. The monthly bank reconciliations for the regular and bail accounts be prepared in a timely manner, all reconciling items contained therein be reviewed for proper disposition and the old regul… | `undated_financial_2017_Audit_c752aa.pdf` p.158 |
| 2017 | 2 | General and Water Utility Capital Funds: a. All older unexpended improvement authorizations continue to be reviewed for possible cancellation. | `undated_financial_2017_Audit_c752aa.pdf` p.158 |
| 2017 | 3 | General Capital Fund: a. The Township determine whether it is feasible to continue to pursue collection of older General Capital Fund grants receivable or whether they should be canceled. | `undated_financial_2017_Audit_c752aa.pdf` p.158 |
| 2017 | 4 | Water Rents: a. A Water Utility Collector be appointed and all water billing adjustments be approved by an employee or official independent of the water rents billing and adjustment process. | `undated_financial_2017_Audit_c752aa.pdf` p.158 |
| 2017 | 5 | Other Trust Funds - Police Outside Duty: a. The billings and collections activity for police salaries for special outside duties be made in accordance with Local Finance Notice 2000-14. | `undated_financial_2017_Audit_c752aa.pdf` p.158 |
| 2018 | 1 | Municipal Court: a. The process of reviewing all Municipal Court assigned but not issued tickets and special complaints over six months old be continued so that they are collected from the respective officers and voided. b. All reconciling items included on the monthly bank reconciliations for the Municipal Court regular and bail accounts be reviewed for proper disposition and the old regular and… | `undated_financial_2018_Audit_529168.pdf` p.159 |
| 2019 | 1 | Municipal Court: a. All reconciling items included on the monthly bank reconciliations for the Municipal Court regular and bail accounts be reviewed for proper disposition and the old regular and bail bank accounts be closed. b. The variance between the monthly bail account bank reconciliation and the monthly bail on account report be reviewed for proper disposition. | `undated_financial_2019_Audit_3c852e.pdf` p.160 |
| 2020 | 1 | Municipal Court: a. All reconciling items included on the monthly bank reconciliation for the Municipal Court regular account be reviewed for proper disposition. | `undated_financial_2020_Audit_8f0547.pdf` p.165 |
| 2021 | – | NONE | `undated_financial_2021_Audit_5d461b.pdf` p.167 |
| 2022 | – | NONE | `undated_financial_2022_Audit_71a61f.pdf` p.165 |
| 2023 | 1 | All employees’ health insurance deductions are withheld on a pre-tax basis going forward, and all new employees of the Township of Nutley have their payroll information reviewed prior to receiving wages. | `undated_financial_2023_Audit_61eaa6.pdf` p.163 |
| 2023 | 2 | The full capacity of the financial technology system be explored and implemented to ensure records are maintained in an effective manner. | `undated_financial_2023_Audit_61eaa6.pdf` p.163 |
| 2024 | 1 | The Township continue to implement the full capacity of the financial technology system to identify any additional areas of implementation to ensure records are maintained in the most effective manner as possible. | `undated_financial_2024_Audit_1ec713.pdf` p.166 |
| 2024 | 2 | The Township prepare a separate billing analysis that is agreed and reconciled to the tax abatement contracts. | `undated_financial_2024_Audit_1ec713.pdf` p.166 |
| 2025 | 1 | The Township review older appropriated grant reserves for recognition, and pursue the Department of Transportation receivables for collection. The Township should also pursue the Department of Environmental Protection grants and loans for collection and recognition. | `undated_financial_2025_Audit_14b4b2.pdf` p.165 |
| 2025 | 2 | That management continue to monitor all transactions and ensure proper record retention and adherence to public contracts law. | `undated_financial_2025_Audit_14b4b2.pdf` p.165 |


What became of the prior year's recommendations ("Corrective Action Plan", verbatim):

| Audit year | Corrective action plan | Source |
|---|---|---|
| 2009 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2009 audit report. Recommendations 1, 2b, 3 and 4 were resolved. Recommendations 2a and 5 are included in the current year recommendations as recommendations 7 and 8 and are in the process of being implemented. | `undated_financial_2009_Audit_b42859.pdf` p.143 |
| 2010 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2009 audit report. Recommendation 6 was resolved. Recommendations 1, 2, 3, 4, 5a, 5b, 7 and 8 are included in the current year recommendations as recommendations 1, 2a, 3, 5, 6a, 6b, 7 and 8a and are in the process of being implemented. | `undated_financial_2010_Audit_6721c1.pdf` p.147 |
| 2011 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2010 audit report. Recommendations 3, 5 and 6a were resolved. Recommendations 1, 2, 4a, 6b, 7 and 8 are included in the current year recommendations as recommendations 1,2, 3a, 4a, 5 and 6 and are in the process of being implemented. | `undated_financial_2011_Audit_dae8db.pdf` p.143 |
| 2012 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2011 audit report. Recommendation 3b and 6a were resolved. Recommendations la, 2a, 2b, 3a, 4a, Sa, and 6b are included in the current year recommendations and are in the process of being implemented. | `undated_financial_2012_Audit_c5f3f8.pdf` p.145 |
| 2013 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2012 audit report. Recommendation 3a was resolved and recommendation 2b was partially resolved. The unresolved portion of recommendation 2b and recommendations la, 2a, 4a, Sa, and 6a are included in the current year recommendations and are in the process of being implemented. | `undated_financial_2013_Audit_daea24.pdf` p.147 |
| 2014 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2013 audit report. Recommendation2b was resolved. Recommendations 7a,2a,3a,4a and 5a are included in the currentyear recommendations and are in the process of being implemented. | `undated_financial_2014_Audit_63f5a5.pdf` p.148 |
| 2015 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2014 audit report. Recommendations lb, 4a and 6a were resolved. Recommendations Ia, 2a, 3a and 5a are included in the current year recommendations and are in the process of being implemented. | `undated_financial_2015_Audit_1d28e2.pdf` p.155 |
| 2016 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2015 audit report. Recommendations la, 2a and 3a are included in the current year recommendations and are in the process of being implemented. | `undated_financial_2016_Audit_7c8325.pdf` p.155 |
| 2017 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2016 audit report. Recommendations la, 2a and 3a are included in the current year recommendations la, 2a and 4a and are in the process of being implemented. | `undated_financial_2017_Audit_c752aa.pdf` p.157 |
| 2018 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2017 audit report. Recommendation 1b was partially resolved and recommendations 2a, 3a, 4a and 5a were resolved in 2018. Recommendations 1a and the unresolved portion of recommendation 1b are included in the current year audit report as recommendations 1a and 1b and are in the process of being implemented. | `undated_financial_2018_Audit_529168.pdf` p.158 |
| 2019 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2018 audit report. During 2019, recommendations 1a and 1d regarding the municipal court's tickets and special complaints assigned but not issued and turnover of monthly regular account receipts, respectively, were resolved and recommendation 1b was partially resolved as the old municipal court bank accounts were clos… | `undated_financial_2019_Audit_3c852e.pdf` p.159 |
| 2020 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2019 audit report. During 2020, recommendation 1a was partially resolved as to the reconciling items included on the Municipal Court monthly bank reconciliation for the bail account and recommendation 1b regarding the variance between the Municipal Court bail account bank reconciliation and the bail on account report… | `undated_financial_2020_Audit_8f0547.pdf` p.164 |
| 2021 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2020 audit report. During 2021, recommendation 1a regarding reconciling items included on the Municipal Court monthly bank reconciliation was resolved. | `undated_financial_2021_Audit_5d461b.pdf` p.166 |
| 2022 | The Township was not required to initiate a corrective action plan since there were no recommendations in the 2021 audit report. | `undated_financial_2022_Audit_71a61f.pdf` p.164 |
| 2023 | The Township was not required to initiate a corrective action plan since there were no recommendations in the 2022 audit report. | `undated_financial_2023_Audit_61eaa6.pdf` p.162 |
| 2024 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2023 audit report. Prior year recommendation 1 regarding employees' health insurance deductions being withheld on a pre-tax basis going forward and all new employees having their payroll information reviewed prior to receiving wages has been resolved. The Township began implementing procedures to ensure that the acco… | `undated_financial_2024_Audit_1ec713.pdf` p.165 |
| 2025 | The Township has initiated a corrective action plan to resolve comments and recommendations from the 2024 audit report. Prior year recommendation 1 regarding the continued implementation of the full capacity of the financial technology system and recommendation 2 regarding a separate billing analysis for tax abatement contracts have been resolved. | `undated_financial_2025_Audit_14b4b2.pdf` p.164 |


### 6.10 Settlements, lawsuits and tax-appeal refunds approved by resolution

Taken from the agenda text of each resolution, with the fullest roll call recorded on it. Amounts are the figures printed on the agenda.

**Settlement agreements (25).** These include labour agreements reached by "negotiated settlement" and disputes over water bills.

| Date | Measure | Agenda text | Roll call | Source |
|---|---|---|---|---|
| 2012-10-02 | RES 260-12 | Authorize Settlement Agreement/Water Consumption Discrepancy/Block 501, Lot 1 | AYE 3, ABSENT 2 (`2012-10-02_minutes_Minutes_055a11.pdf` p.69) | `2012-10-02_agenda_Agenda_72bfe9.pdf` p.2 |
| 2013-03-19 | RES 83-13 | Authorizing Settlement of Litigation/NJDEP V. Occidental Chemical Corporation/Docket No. ESX-L-9868-05 | AYE 5 (`2013-03-19_minutes_Minutes_6981a6.pdf` p.151) | `2013-03-19_agenda_Agenda_d4f7ac.pdf` p.3 |
| 2014-10-07 | RES 234-14 | Discrepancy of Water Consumption & Billing/113 Raymond Avenue/Cancel Charges of $276.00/ Township Shall Accept Settlement of $111.43 | AYE 5 (`2014-10-07_minutes_Minutes_3abe51.pdf` p.80) | `2014-10-07_agenda_Agenda_76f95e.pdf` p.2 |
| 2014-10-07 | RES 236-14 | Discrepancy of Water Consumption & Billing/167 Mountainview Avenue/Cancel Charges of $1,283.22/Township Shall Accept Total Settlement of $854.65 | AYE 5 (`2014-10-07_minutes_Minutes_3abe51.pdf` p.119) | `2014-10-07_agenda_Agenda_76f95e.pdf` p.2 |
| 2014-10-07 | RES 242-14 | Discrepancy of Water Consumption & Billing/215 Park Avenue/Cancel Charges of $1,227.05/Township Shall Accept Total Settlement of 182.25 | AYE 5 (`2014-10-07_minutes_Minutes_3abe51.pdf` p.120) | `2014-10-07_agenda_Agenda_76f95e.pdf` p.2 |
| 2014-12-16 | RES 317-14 | Authorize Cancellation of Water Charges/32 Plymouth Road, Nutley, New Jersey/Cancel Amount of $1,180.36 and Accept Settlement of $900.00 | AYE 5 (`2014-12-16_minutes_Minutes_f0ccbd.pdf` p.87) | `2014-12-16_agenda_Agenda_40b657.pdf` p.2 |
| 2017-03-07 | RES 70-17 | Settlement Agreement between the Township of Nutley and PBA Local 33 and PBA Local 33 (Superiors) Agreement for a four (4) year term from January 1, 2017 to December 31, 2020 | AYE 5 (`2017-03-07_resolution_Resolutions_189202.pdf` p.15) | `2017-03-07_agenda_Agenda_1d202b.pdf` p.3 |
| 2018-10-16 | RES 238-18 | Authorize COAH settlement agreement and memorialize the terms and conditions of the Mt. Laurel Litigation settlement | AYE 5 (`2018-10-16_resolution_Resolutions_09bb7d.pdf` p.10) | `2018-10-16_agenda_Agenda_f65474.pdf` p.3 |
| 2019-03-05 | RES 69-19 | Authorize the execution of a Property Tax Appeal Settlement Agreement between the Township of Nutley and P.B. Nutclif Master, L.L.C. | AYE 5 (`2019-03-05_resolution_Resolutions_5548c9.pdf` p.8) | `2019-03-05_agenda_Agenda_dff0c0.pdf` p.3 |
| 2019-12-03 | RES 324-19 | Authorize a two-year contract with Teamsters Local 97 in accordance with the terms and conditions outlined in the negotiated settlement/contract | AYE 5 (`2019-12-03_resolution_Resolutions_ebfb39.pdf` p.26) | `2019-12-03_agenda_Agenda_b663b7.pdf` p.4 |
| 2020-06-04 | RES 124-20 | Authorize amendment of the original settlement agreement in order to resolve the Matter of the Application of the Township of Nutley for A Determination of Mount Laurel Compliance/ COAH | AYE 4, ABSENT 1 (`2020-06-04_resolution_Resolutions_5cc103.pdf` p.16) | `2020-06-04_agenda_Agenda_2b8bb9.pdf` p.2 |
| 2021-03-02 | RES 44-21 | Authorize the Township of Nutley to enter into a contract with Teamsters Local 97 in accordance with the terms and conditions set forth in the Negotiated Settlement/Contract signed on February 23, 2021 | AYE 5 (`2021-03-02_resolution_BOC_Resolutions_-_3-2-21_91a626.pdf` p.14) | `2021-03-02_agenda_BOC_Agenda_-_3-2-21_a003ea.pdf` p.2 |
| 2021-08-17 | RES 199-21 | Acknowledge and accept Highfield Lane Settlement Agreement | AYE 5 (`2021-08-17_resolution_BOC_Resolutions_-_8-17-21_750bf6.pdf` p.17) | `2021-08-17_agenda_BOC_Agenda_-_8-17-21_3c94e2.pdf` p.3 |
| 2022-03-15 | RES 79-22 | Authorize the execution of a Settlement Agreement with Plaintiff, Scott Madlinger/ Production of the documents requested in the OPRA Request, docket number ESX-L-1217-22 | AYE 4, ABSENT 1 (`2022-03-15_minutes_BOC_Minutes_-_3-15-22_f63c24.pdf` p.30) | `2022-03-15_agenda_BOC_Agenda_-_3-15-22_28577e.pdf` p.3 |
| 2022-04-19 | RES 116-22 | Resolution of the Board of Commissioners authorizing a settlement agreement with Arthur Merchant/ OPRA | AYE 4, ABSENT 1 (`2022-04-19_minutes_BOC_Minutes_-_4-19-22_1ca15d.pdf` p.14) | `2022-04-19_agenda_BOC_Agenda_-_4-19-22_92a0bb.pdf` p.3 |
| 2022-05-03 | RES 137-22 | Authorize a settlement agreement with Diamond Spring Real Estate Investment Inc. | AYE 5 (`2022-05-03_resolution_BOC_Resolutions_-_5-3-22_701bd6.pdf` p.11) | `2022-05-03_agenda_BOC_Agenda_-_5-3-22_d40d55.pdf` p.3 |
| 2022-12-06 | RES 362-22 | Resolution ratifying a five-year contract extension with Teamsters Local 97 in accordance with the terms and conditions set forth in the Negotiated Settlement | AYE 4, ABSENT 1 (`2022-12-06_resolution_BOC_Resolutions_-_12-6-22_567e8e.pdf` p.34) | `2022-12-06_agenda_BOC_Agenda_-_12-6-22_bf2263.pdf` p.5 |
| 2023-06-20 | RES 148-23 | Award of contract to Inglesino Taylor 600 Parsippany Road, Suite 204, Parsippany NJ 07054/Ongoing settlement negotiations | AYE 5 (`2023-06-20_minutes_BOC_Minutes_-_6-20-23_d36bfb.pdf` p.27) | `2023-06-20_agenda_BOC_Agenda_-_6-20-23_a4ebd3.pdf` p.3 |
| 2024-12-17 | RES 381-24 | Authorized the execution of a settlement agreement with the International Association of EMTs and Paramedics, Local R2-806 / PERC Docket No. CO-2022-207 / Total payment: $14,000.00 | AYE 4, ABSENT 1 (`2024-12-17_resolution_BOC_Resolutions_-_12-17-24_94715a.pdf` p.34) | `2024-12-17_agenda_BOC_Agenda_-_12-17-24_5bbf0c.pdf` p.4 |
| 2025-06-03 | RES 141-25 | Authorize the execution of a settlement agreement with Prism for the development of the ON3 Campus and the settlement of litigation between Nutley and Prism | AYE 5 (`2025-06-03_resolution_BOC_Resolutions_-_6-3-25_6019ea.pdf` p.13) | `2025-06-03_agenda_BOC_Agenda_-_6-3-25_7cf514.pdf` p.4 |
| 2025-06-17 | RES 144-25 | Authorize the execution of a settlement document with PB Nutclif Master, LLC in a form acceptable to the Township Attorney for a total amount of $177,996.71 | AYE 4, ABSENT 1 (`2025-06-17_minutes_BOC_Minutes_-_6-17-25_fe1659.pdf` p.37) | `2025-06-17_agenda_BOC_Agenda_-_6-17-25_0d45b9.pdf` p.3 |
| 2025-07-15 | RES 190-25 | Resolution re-authorizing the execution of the Global Settlement Agreement with PB Nutclif Master, LLC | AYE 5 (`2025-07-15_resolution_BOC_Resolutions_-_7-15-25_daab0c.pdf` p.8) | `2025-07-15_agenda_BOC_Agenda_-_7-15-25_e1d701.pdf` p.3 |
| 2026-05-19 | RES 132-26 | Authorize the execution of a Settlement Agreement with Railroad Management Company concerning the dispute relating to fees for pipe, wire, and private grade crossing occupation privileges | AYE 4, ABSENT 1 (`2026-05-19_resolution_BOC_Resolutions_-_5-19-26_605ab6.pdf` p.15) | `2026-05-19_agenda_BOC_Agenda_-_5-19-26_a6d175.pdf` p.4 |
| 2026-11-05 | RES 322-26 | Execute a mutual release settlement with Murray Paving & Concrete, LLC for the Emergency Rescue Squad Interior Alterations Project / Total refund: $82,746.61 | no roll call online | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-12-15 | RES 393-26 | Resolution requesting approval of items of revenue and appropriation Chapter 159 FY26/ National Opiod Settlements/ $19,638.10 | no roll call online | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |


**Lawsuits and outside lawyers named in resolutions (28).** Contracts for outside litigation counsel and other items that name a docket or a lawsuit:

| Date | Measure | Agenda text | Roll call | Source |
|---|---|---|---|---|
| 2016-02-16 | RES 52-16 | A . uth . ori ze Award of Contract for Professional Services with John P. Inglesino of Ing,le,sin,o, Webster, Wyciskala & Taylor, LLC, 600 Parsippany Road Suite 204, Parsippany, New Jersey 07054 to ..,, represent the Township in… | AYE 5 (`2016-02-16_resolution_BOC_Resolutions_-_2-16-16_0a9718.pdf` p.5) | `2016-02-16_agenda_Agenda_4d7aa3.pdf` p.2 |
| 2016-12-29 | RES 354-16 | Authorized To Enter Into a Contract with Inglesino, Webster, Wyciskala & Taylor, LLC / Provide Legal Counsel Services Concerning Litigation Related to COAH / / Hourly Rate of $215.00 & $100 for Paralegal or Law Clerk /January 1,… | AYE 5 (`2016-12-29_resolution_Resolutions_e3b038.pdf` p.6) | `2016-12-29_agenda_Agenda_62797f.pdf` p.2 |
| 2016-12-29 | RES 359-16 | Authorized To Enter Into a Contract with Inglesino, Webster, Wyciskala & Taylor, LLC / Provide Professional Services with Regard to Hoffmann La Roche Litigation/ Hourly Rate of $215.00 & $100 for Paralegal or Law Clerk /January 1… | AYE 5 (`2016-12-29_resolution_Resolutions_e3b038.pdf` p.12) | `2016-12-29_agenda_Agenda_62797f.pdf` p.3 |
| 2018-01-02 | RES 3-18 | Authorize To Enter Into a Contract with Inglesino, Webster, Wyciskala & Taylor, LLC / Provide Legal Counsel Services Concerning Litigation Related to COAH / January 1, 2018 Through December 31, 2018 | AYE 4, ABSENT 1 (`2018-01-02_resolution_Resolutions_a53684.pdf` p.4) | `2018-01-02_agenda_Agenda_60f37a.pdf` p.2 |
| 2018-01-16 | RES 21-18 | Authorize award of non-fair and open contract to Inglesino, Webster, Wyciskala & Taylor, LLC / Legal counsel / Litigation related to Hoffmann-LaRoche redevelopment / Not to exceed $75,000.00 | AYE 5 (`2018-01-16_resolution_Resolutions_97b528.pdf` p.26) | `2018-01-16_agenda_Agenda_743a4e.pdf` p.3 |
| 2018-02-06 | RES 46-18 | Authorize to enter into a contract with Angelo Cifelli, Jr., Esq. for Professional Services / Land Use Policies and Litigation / Not to exceed $17,000.00 | AYE 4, ABSENT 1 (`2018-02-06_resolution_Resolutions_58c59d.pdf` p.28) | `2018-02-06_agenda_Agenda_6c3d39.pdf` p.3 |
| 2018-09-18 | RES 204-18 | Award Professional Service Contract to Hendricks Appraisal Company, LLC / Professional Real Estate Appraiser for litigation support in the matter of Sutton vs. Roche and the Township of Nutley / Not to exceed $5,000.00 / Septembe… | AYE 5 (`2018-09-18_resolution_Resolutions_016747.pdf` p.1) | `2018-09-18_agenda_Agenda_69f991.pdf` p.2 |
| 2018-12-04 | RES 281-18 | Authorize execution of contract with Inglesino, Webster, Wyciskala & Taylor, LLC / Counsel concerning litigation related to the redevelopment of the former Hoffmann-La Roche campus / Not to exceed $75,000.00 / January 1, 2019 thr… | AYE 5 (`2018-12-04_resolution_Resolutions_9a7611.pdf` p.13) | `2018-12-04_agenda_Agenda_edd3ef.pdf` p.5 |
| 2018-12-18 | RES 314-18 | Authorize professional services contract to Inglesino, Webster, Wyciskala & Taylor, LLC/ Legal counsel / Litigation related to Hoffmann-LaRoche redevelopment / Not to exceed $95,000.00 | AYE 3, ABSENT 2 (`2018-12-18_resolution_Resolutions_8cf2b0.pdf` p.10) | `2018-12-18_agenda_Agenda_e32028.pdf` p.4 |
| 2019-01-15 | RES 16-19 | Authorize Change Order No. 1 / Piro, Zinna, Cifelli, Paris & Genitempo / Land Use Litigation Contract / Total increase: $1,136.00 | AYE 5 (`2019-01-15_resolution_Resolutions_c03ae8.pdf` p.9) | `2019-01-15_agenda_Agenda_85324e.pdf` p.4 |
| 2019-03-05 | RES 67-19 | Award professional services contract to Angelo Cifelli, Esq. of Piro, Zinna, Cifelli & Genitempo / Land Use Policies and Litigation / January 1, 2019 through December 31, 2019 / Not to exceed $17,000.00 | AYE 5 (`2019-03-05_resolution_Resolutions_5548c9.pdf` p.5) | `2019-03-05_agenda_Agenda_dff0c0.pdf` p.3 |
| 2019-05-07 | RES 121-19 | Change Order No. 1 / Law Firm of Piro, Zinna, Cifelli, Paris & Genitempo, 360 Passaic Avenue, Nutley 07110 /Land Use Litigation / Increase of $330.00 | AYE 4, ABSENT 1 (`2019-05-07_resolution_Resolutions_8a8799.pdf` p.6) | `2019-05-07_agenda_Agenda_292454.pdf` p.4 |
| 2019-12-03 | RES 315-19 | Authorize execution of contract with Inglesino, Webster, Wyciskala & Taylor, LLC / Counsel concerning litigation related to the redevelopment of the former Hoffmann-La Roche campus / Not to exceed $75,000.00 / January 1, 2020 thr… | AYE 5 (`2019-12-03_resolution_Resolutions_ebfb39.pdf` p.16) | `2019-12-03_agenda_Agenda_b663b7.pdf` p.3 |
| 2019-12-03 | RES 321-19 | Authorize execution of professional service contract with Angelo Cifelli, Esq. / Legal Counsel Services regarding Municipal Land Use Policies and Litigation / January 1, 2020 through December 31, 2020/ Not to exceed $17,000.00 | AYE 5 (`2019-12-03_resolution_Resolutions_ebfb39.pdf` p.22) | `2019-12-03_agenda_Agenda_b663b7.pdf` p.4 |
| 2020-02-04 | RES 34-20 | Change Order No. 1 for Piro, Zinna, Cifelli, Paris & Genitempo, LLC / Legal Counsel concerning Land Use Litigation / Total change order: $114.98 | AYE 4, ABSENT 1 (`2020-02-04_resolution_Resolutions_2d36fc.pdf` p.15) | `2020-02-04_agenda_Agenda_d84325.pdf` p.4 |
| 2021-04-06 | RES 74-21 | Award of non-fair and open contract to John P. Inglesino of lnglesino, Webster, Wyciskala & Taylor, LLC., 600 Parsippany Road, Suite 204, Parsippany, New Jersey 07054 for legal counsel to continue to represent the Township in lit… | AYE 5 (`2021-04-06_resolution_BOC_Resolutions_-_4-6-21_329f5a.pdf` p.7) | `2021-04-06_agenda_BOC_Agenda_-_4-6-21_39f694.pdf` p.5 |
| 2021-10-19 | RES 276-21 | Approve the award of a professional services contract to John P. Inglesino, Esq., of the firm of Inglesino, Webster, Wyciskala & Taylor, LLC pursuant to a non-fair and open process in accordance with the provisions of N.J.S.A. 19… | AYE 5 (`2021-10-19_resolution_BOC_Resolutions_-_10-19-21_48005e.pdf` p.13) | `2021-10-19_agenda_BOC_Agenda_-_10-19-21_634eaa.pdf` p.3 |
| 2021-11-04 | RES 287-21 | Award of non-fair and open contract to Zimmerer, Murray, Conyngham and Kunzier, Park 80 West, Plaza Two, 250 Pehle Avenue, Suite 108, Saddle Brook, NJ 07663/ for legal counsel to represent the ZBA in litigation regarding PB Nutcl… | AYE 5 (`2021-11-04_resolution_BOC_Resolutions_-_11-4-21_2c2d16.pdf` p.10) | `2021-11-04_agenda_BOC_Agenda_-_11-4-21_6916f3.pdf` p.4 |
| 2023-08-15 | RES 168-23 | Award of non-fair and non-open contract to the Law Firm of Gaccione & Pomaco, P.C., One Boland Drive, Suite 102, West Orange, NJ 07052/ Outside Litigation Counsel to represent the Township in the matter Malik Saqib vs. Township o… | AYE 4, ABSENT 1 (`2023-08-15_resolution_BOC_Resolutions_-_8-15-23_65a22c.pdf` p.3) | `2023-08-15_agenda_BOC_Agenda_-_8-15-23_7f15a2.pdf` p.3 |
| 2023-11-09 | RES 283-23 | Award of non-fair and non-open contract to the Law Firm of Gaccione & Pomaco, P.C. / Outside Litigation Counsel to represent the Township in the matter Malik Saqib vs. Township of Nutley Zoning Board, Docket No. ESX-L002816-23/ N… | AYE 5 (`2023-11-09_resolution_BOC_Resolutions_-_11-9-23_29358f.pdf` p.29) | `2023-11-09_agenda_BOC_Agenda_-_11-9-23_71b6d2.pdf` p.5 |
| 2024-03-05 | RES 58-24 | Authorize and approve a non-fair and non-open contract for Professional Services for outside litigation counsel/ Mathew James Troiano Esq & John E. Horan Esq of the Law Firm of Einhorn Barbarito / Not to exceed $30,000.00 | AYE 4; only 4 members recorded (`2024-03-05_minutes_BOC_Minutes_-_3-5-24_7983f4.pdf` p.42) | `2024-03-05_agenda_BOC_Agenda_-_3-5-24_f618e0.pdf` p.3 |
| 2024-10-15 | RES 300-24 | Authorize contract for professional legal services / Outside litigation counsel with Bruno and Ferraro, Esqs. / Auriemma vs. Township of Nutley et al. Docket No. ESX-L-1982-23/ Not to exceed $15,000 | AYE 5 (`2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf` p.54) | `2024-10-15_agenda_BOC_Agenda_-_10-15-24_b9fa1c.pdf` p.5 |
| 2024-11-21 | RES 333-24 | Authorize the execution of a 2025 contract for professional legal services with Gaccione & Pomaco, P.C., pursuant to a non-fair and open process in accordance with N.J.S.A. 19:44A-20.5 / Legal services pertaining to Malik Saqib v… | AYE 5 (`2024-11-21_resolution_BOC_Resolutions_-_11-21-24_5e7d21.pdf` p.8) | `2024-11-21_agenda_BOC_Agenda_-_11-21-24_9b1c68.pdf` p.4 |
| 2025-01-07 | RES 10-25 | Award of Professional Services contract to Gaccione & Pomaco, LLC / Outside litigation counsel to represent the Township in the matter PB Nutclif Master, LLC v. Nutley Zoning Board, Docket No. ESX-L-002816-23 / Total: not to exce… | AYE 5 (`2025-02-04_resolution_BOC_Resolutions_-_2-4-25_aca804.pdf` p.13) | `2025-01-07_agenda_BOC_Agenda_-_1-7-25_6a8833.pdf` p.4 |
| 2025-10-21 | RES 283-25 | Professional Services contract award to Bruno and Ferraro, Esqs. / Outside Litigation Counsel in reference to Auriemma vs. Township of Nutley et al. Docket No. ESX-L-1982-23 / Term: October 15, 2025 through October 14, 2026 / Tot… | AYE 5 (`2025-10-21_resolution_BOC_Resolutions_-_10-21-25_8669e7.pdf` p.14) | `2025-10-21_agenda_BOC_Agenda_-_10-21-25_018cba.pdf` p.3 |
| 2025-12-16 | RES 358-25 | Award of non-fair and non-open contract to the Law Firm of Gaccione & Pomaco, P.C. / Outside Litigation Counsel to represent the Township in the matter Malik Saqib vs. Township of Nutley Zoning Board, Docket No. ESX-L002816-23/ N… | AYE 4, ABSENT 1 (`2025-12-16_resolution_BOC_Resolutions_-_12-16-25_81f7ef.pdf` p.7) | `2025-12-16_agenda_BOC_Agenda_-_12-16-25_a9deda.pdf` p.4 |
| 2026-10-20 | RES 285-26 | Professional Services contract award to Bruno and Ferraro, Esqs. / Outside Litigation Counsel in reference to Auriemma vs. Township of Nutley et al. Docket No. ESX-L-1982-23 / Term: October 15, 2026 through October 14, 2027 / Tot… | AYE 5 (`2026-10-20_resolution_BOC_Resolutions_-_10-20-26_34950c.pdf` p.17) | `2026-10-20_agenda_BOC_Agenda_-_10-20-26_7f348a.pdf` p.3 |
| 2026-12-15 | RES 387-26 | Contract Award / Gaccione & Pomaco, P.C. / Outside litigation counsel to represent the Township in the matter of Malik Saqib vs Township of Nutley Zoning Board, Docket No. ESX-L002816-23 /January 1, 2027 through December 31, 2027… | no roll call online | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.6 |


**PB Nutclif Master, LLC (the former Roche site).** A 2016 resolution names the Roche site owner and its successors: "Hoffmann-La Roche, Inc. ("HLR") is the fee owner of the Property ... including but not limited to PB Nutclif Med, LLC" (`2016-08-02_resolution_Resolutions_4d4f15.pdf` p.10). Every agenda item that names PB Nutclif, in order:

| Date | Measure | Agenda text | Roll call | Source |
|---|---|---|---|---|
| 2017-02-07 | RES 40-17 | Authorize Escrow Agreement with PB Nutclif Master, LLC / Provide for payment/reimbursement of Township expenses related to the potential redevelopment of all or portions of the remaining HLR Redevelopment Area | AYE 5 (`2017-02-07_resolution_Resolutions_4b6abc.pdf` p.7) | `2017-02-07_agenda_Agenda_074e47.pdf` p.2 |
| 2018-06-19 | RES 159-18 | Authorize Dominic Ferry to sign the Certification and Consent Sections of the NJDEP Treatment Works Application / 340 Kingsland Street / PB Nutclif Master, LLC | AYE 4, ABSENT 1 (`2018-06-19_resolution_Resolutions_c4b3c6.pdf` p.16) | `2018-06-19_agenda_Agenda_0fdb36.pdf` p.3 |
| 2018-08-20 | RES 186-18 | Designate PB Nutclif Master, LLC as the approved redeveloper / Nutley Phase IIA Redevelopment Plan | AYE 4, ABSENT 1 (`2018-08-20_resolution_Resolutions_89afbc.pdf` p.3) | `2018-08-20_agenda_Agenda_3dd200.pdf` p.2 |
| 2018-11-20 | RES 273-18 | Authorize the execution of a redevelopment agreement between the Township of Nutley and PB Nutclif Master, LLC and designate PB Nutclif Master, LLC as redeveloper of the portion of the redevelopment area covered by the Nutley Pha… | AYE 5 (`2018-11-20_resolution_Resolutions_3c29d3.pdf` p.20) | `2018-11-20_agenda_Agenda_5772a6.pdf` p.3 |
| 2019-03-05 | RES 69-19 | Authorize the execution of a Property Tax Appeal Settlement Agreement between the Township of Nutley and P.B. Nutclif Master, L.L.C. | AYE 5 (`2019-03-05_resolution_Resolutions_5548c9.pdf` p.8) | `2019-03-05_agenda_Agenda_dff0c0.pdf` p.3 |
| 2020-02-04 | RES 35-20 | Authorize and approve the First Amendment to Redevelopment Agreement by and between the Board of Commissioners of the Township of Nutley, as a redevelopment entity, and PB Nutclif Master, LLC, concerning a portion of the Phase II… | AYE 4, ABSENT 1 (`2020-02-04_resolution_Resolutions_2d36fc.pdf` p.18) | `2020-02-04_agenda_Agenda_d84325.pdf` p.4 |
| 2020-02-04 | RES 37-20 | Authorize escrow agreements with PB Nutclif Master LLC. Providing for a payment / Reimbursement of Township expenses relating to the redevelopment of portions of the Hoffman-La Roche Redevelopment area | AYE 4, ABSENT 1 (`2020-02-04_resolution_Resolutions_2d36fc.pdf` p.25) | `2020-02-04_agenda_Agenda_d84325.pdf` p.4 |
| 2020-09-01 | RES 194-20 | Authorize Refund of the 10% performance Bond to PB Nutcliff in the amount of $29,526.50 / Phase I Roadway Bond for Seton Hall Hackensack Meridian School | AYE 5 (`2020-09-01_resolution_Resolutions_9360f1.pdf` p.10) | `2020-09-01_agenda_Agenda_8cf90d.pdf` p.3 |
| 2021-10-19 | RES 276-21 | Approve the award of a professional services contract to John P. Inglesino, Esq., of the firm of Inglesino, Webster, Wyciskala & Taylor, LLC pursuant to a non-fair and open process in accordance with the provisions of N.J.S.A. 19… | AYE 5 (`2021-10-19_resolution_BOC_Resolutions_-_10-19-21_48005e.pdf` p.13) | `2021-10-19_agenda_BOC_Agenda_-_10-19-21_634eaa.pdf` p.3 |
| 2021-11-04 | RES 287-21 | Award of non-fair and open contract to Zimmerer, Murray, Conyngham and Kunzier, Park 80 West, Plaza Two, 250 Pehle Avenue, Suite 108, Saddle Brook, NJ 07663/ for legal counsel to represent the ZBA in litigation regarding PB Nutcl… | AYE 5 (`2021-11-04_resolution_BOC_Resolutions_-_11-4-21_2c2d16.pdf` p.10) | `2021-11-04_agenda_BOC_Agenda_-_11-4-21_6916f3.pdf` p.4 |
| 2022-03-15 | RES 80-22 | Authorize Sewer Connection and Service Agreement PB Nutclif Master, LLC/ Wheeling Fee being apportioned to Clifton and PB | AYE 4, ABSENT 1 (`2022-03-15_minutes_BOC_Minutes_-_3-15-22_f63c24.pdf` p.22) | `2022-03-15_agenda_BOC_Agenda_-_3-15-22_28577e.pdf` p.4 |
| 2022-03-15 | RES 87-22 | Authorize to refund the Performance Surety Bond for the storage facility at 111 Ideation Way, to PB Nutclif Master, LLC/ Total amount of refund: $8,578.31 | AYE 4, ABSENT 1 (`2022-03-15_minutes_BOC_Minutes_-_3-15-22_f63c24.pdf` p.32) | `2022-03-15_agenda_BOC_Agenda_-_3-15-22_28577e.pdf` p.4 |
| 2025-01-07 | RES 10-25 | Award of Professional Services contract to Gaccione & Pomaco, LLC / Outside litigation counsel to represent the Township in the matter PB Nutclif Master, LLC v. Nutley Zoning Board, Docket No. ESX-L-002816-23 / Total: not to exce… | AYE 5 (`2025-02-04_resolution_BOC_Resolutions_-_2-4-25_aca804.pdf` p.13) | `2025-01-07_agenda_BOC_Agenda_-_1-7-25_6a8833.pdf` p.4 |
| 2025-02-04 | RES 45-25 | Authorize the execution of a Stipulation with PB Nutclif Master, LLC / Escrow refund in the amount of $119,161.97 | AYE 4, ABSENT 1 (`2025-02-04_minutes_BOC_Meeting_Minutes_-_2-4-25_b536f0.pdf` p.27) | `2025-02-04_agenda_BOC_Agenda_-_2-4-25_547f12.pdf` p.3 |
| 2025-06-17 | RES 144-25 | Authorize the execution of a settlement document with PB Nutclif Master, LLC in a form acceptable to the Township Attorney for a total amount of $177,996.71 | AYE 4, ABSENT 1 (`2025-06-17_minutes_BOC_Minutes_-_6-17-25_fe1659.pdf` p.37) | `2025-06-17_agenda_BOC_Agenda_-_6-17-25_0d45b9.pdf` p.3 |
| 2025-07-15 | RES 188-25 | Resolution authorizing PB Nutclif Master, LLC as Redeveloper of the redevelopment area covered by the Roche Southside Kingsland Redevelopment Plan. | AYE 5 (`2025-07-15_resolution_BOC_Resolutions_-_7-15-25_daab0c.pdf` p.5) | `2025-07-15_agenda_BOC_Agenda_-_7-15-25_e1d701.pdf` p.3 |
| 2025-07-15 | RES 189-25 | Resolution authorizing the execution of the redevelopment agreement with PB Nutclif Master LLC covering the Roch Innovation Center Redevelopment Plan. | AYE 5 (`2025-07-15_resolution_BOC_Resolutions_-_7-15-25_daab0c.pdf` p.7) | `2025-07-15_agenda_BOC_Agenda_-_7-15-25_e1d701.pdf` p.3 |
| 2025-07-15 | RES 190-25 | Resolution re-authorizing the execution of the Global Settlement Agreement with PB Nutclif Master, LLC | AYE 5 (`2025-07-15_resolution_BOC_Resolutions_-_7-15-25_daab0c.pdf` p.8) | `2025-07-15_agenda_BOC_Agenda_-_7-15-25_e1d701.pdf` p.3 |
| 2025-07-15 | RES 191-25 | Resolution Determining that the application documents submitted by PB Nutclif Master LLC in regard to the property located at 41-47, 44-50and 54 Windsor Place are consistent with the redevelopment plan and the Township's Mater Pl… | AYE 5 (`2025-07-15_resolution_BOC_Resolutions_-_7-15-25_daab0c.pdf` p.10) | `2025-07-15_agenda_BOC_Agenda_-_7-15-25_e1d701.pdf` p.3 |


Bill-list payments to PB Nutclif Master LLC (5, $803,357.63 in all):

| Bill list | P.O. | Amount | Source |
|---|---|---|---|
| 2020-06-16 | 20-01690 | $587,203.81 | `2020-06-16_bill_list_Bill_List_0de81f.pdf` p.1 |
| 2020-10-06 | 20-02737 | $29,526.50 | `2020-10-06_bill_list_Bill_List_7aa720.pdf` p.7 |
| 2020-12-01 | 20-02942 | $52.30 | `2020-12-01_bill_list_BIll_List_4ae510.pdf` p.1 |
| 2022-04-19 | 22-01071 | $8,578.31 | `2022-04-19_bill_list_BOC_Bill_List_-_4-19-22_0a1355.pdf` p.4 |
| 2025-06-17 | 25-01885 | $177,996.71 | `2025-06-17_bill_list_BOC_Bill_List_-_6-17-25_805707.pdf` p.1 |


The $587,203.81 on the 2020-06-16 list matches the tax-overpayment refund for 340 Kingsland Street (the PB Nutclif site, RES 159-18 above) in RES 130-20: "340 KINGSLAND STREET $587,203.81/2020" (`2020-06-04_resolution_Resolutions_5cc103.pdf` p.17).


What the 2025 settlement resolved, in the resolution's words: PB Nutclif appealed to the Essex County Construction Board of Appeals "alleging that certain invoices were improperly charged against PB Nutclif's escrow accounts"; the first appeal "resulted in the Board affirming PB Nutclif's appeal in the amount of $127,608.31", a second appeal concerned "$52,418.81", and the Township agreed to "refund PB Nutclif $177,996.71" (`2025-06-17_resolution_BOC_Resolutions_-_6-17-25_679cd6.pdf` p.7). Escrow accounts pay the Township's outside professionals for reviewing a developer's applications. The governing law, N.J.S.A. 40:55D-53.2a(d): "If a charge is disallowed after payment to a professional or consultant who is not an employee of the municipality, the professional or consultant shall reimburse the municipality in the amount of any such disallowed charge." No record online says which professionals' invoices were disallowed or whether any reimbursed the Township.


**Property-tax refunds after successful tax appeals (66 resolutions).** Refunds the Board authorized after a Tax Court or County Board of Taxation judgment, by year:

| Year | Resolutions | Sum of amounts printed | Largest |
|---|---|---|---|
| 2009 | 7 | $36,215.09 | $17,691.87 (RES 191-09, 2009-07-07) |
| 2010 | 7 | $68,907.57 | $30,387.63 (RES 213-10, 2010-08-17) |
| 2011 | 6 | $48,368.19 | $13,429.99 (RES 228-11, 2011-11-01) |
| 2012 | 4 | $40,432.73 | $17,804.68 (RES 191-12, 2012-08-07) |
| 2013 | 11 | $175,316.00 | $50,230.95 (RES 165-13, 2013-07-02) |
| 2014 | 5 | $24,806.58 | $15,752.09 (RES 161-14, 2014-07-15) |
| 2016 | 5 | $127,549.32 | $63,881.85 (RES 178-16, 2016-07-05) |
| 2018 | 6 | $78,477.43 | $44,207.88 (RES 27-18, 2018-02-06) |
| 2019 | 2 | $4,289.00 | $3,492.00 (RES 124-19, 2019-05-07) |
| 2020 | 2 | $32,291.96 | $25,885.00 (RES 299-20, 2020-12-15) |
| 2021 | 2 | $2,676.82 | $2,058.24 (RES 15-21, 2021-01-19) |
| 2024 | 3 | $12,233.66 | $6,524.68 (RES 74-24, 2024-04-02) |
| 2025 | 4 | $49,342.27 | $23,630.47 (RES 65-25, 2025-03-04) |
| 2026 | 2 | $28,921.03 | $15,247.41 (RES 185-26, 2026-08-04) |


**National opioid settlement money.** 5 resolutions (2022–2026) insert opioid-settlement grant revenue into the budget; amounts printed: $118,497.76 in all (RES 226-24 prints no amount). This is money paid to the Township, not a settlement it made.


### 6.11 The municipal tax levy, year by year

The "amount to be raised by taxation for municipal purposes" (budget line 07-190) is the part of Nutley's property tax that the Board sets in its budget. It does not include the minimum library tax (line 07-192), which the budget lists separately, or the school and county taxes, which are not part of the municipal budget. N.J.S.A. 40A:4-45.45(a)(1): "In the preparation of its budget the amount to be raised by taxation by a local unit shall not exceed ... the sum of new ratables, the adjusted tax levy, and the total of waivers approved"; each budget's levy cap sheet shows that calculation, and the same section lists the exclusions.

| Year | Adopted levy (07-190) | At introduction | Changed at adoption | Change from previous year | Source and quote | Times read | Next year's budget prints for this year |
|---|---|---|---|---|---|---|---|
| 2008 | $33,216,200.81 |  |  |  | `undated_financial_2008_Adopted_Municipal_Budget_371d38.pdf` p.1: "RAISED BY TAXATION FOR MUNICIPAL PURPOSES (Item 6{a), Sheet 11} 07-190 $33,216,200.81" | 3 | agrees ($33,216,200.81, 2009 budget p.21) |
| 2009 | $34,347,174.61 |  |  | +3.4% | `undated_financial_2009_Adopted_Municipal_Budget_7f0a15.pdf` p.5: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 34,347,174.61" | 3 | agrees ($34,347,174.61, 2010 budget p.20) |
| 2010 | $36,868,382.79 |  |  | +7.3% | `undated_financial_2010_Adopted_Municipal_Budget_186d0b.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 36,868,382.79" | 3 | agrees ($36,868,382.79, 2011 budget p.20) |
| 2011 | not online | $36,698,347.74 |  |  | `undated_financial_2011_Introduced_Municipal_Budget_dbd386.pdf` p.4 |  |  |
| 2012 | $36,682,199.00 | $36,682,199.00 | no change |  | `undated_financial_2012_Adopted_Municipal_Budget_e96bf7.pdf` p.6: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 36,682,199.00" | 3 | agrees ($36,682,199.00, 2013 budget p.22) |
| 2013 | $37,356,357.00 | $37,356,357.00 | no change | +1.8% | `undated_financial_2013_Adopted_Municipal_Budget_f0ac57.pdf` p.5: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 37,356,357.00" | 3 | agrees ($37,356,357.00, 2014 budget p.21) |
| 2014 | $37,139,530.59 | $37,139,530.59 | no change | -0.6% | `undated_financial_2014_Adopted_Municipal_Budget_36dd0a.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 37,139,530.59" | 4 | agrees ($37,139,530, 2015 budget p.20) |
| 2015 | $36,909,843.44 | $37,001,510.44 | -91,667.00 | -0.6% | `undated_financial_2015_Adopted_Municipal_Budget_7cea48.pdf` p.20: "Local Tax for Munici Pu 07-190 36,909,843.44" | 2 | agrees ($36,909,843.44, 2016 budget p.19) |
| 2016 | $37,687,738.87 | $37,687,738.87 | no change | +2.1% | `undated_financial_2016_Adopted_Municipal_Budget_b5229d.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 37,687,738.87" | 4 | agrees ($37,687,738.87, 2017 budget p.19) |
| 2017 | $38,708,374.69 | $39,184,374.69 | -476,000.00 | +2.7% | `undated_financial_2017_Adopted_Municipal_Budget_90aa5f.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 38,708,374.69" | 3 |  |
| 2018 | $40,152,370.40 | $40,152,370.40 | no change | +3.7% | `undated_financial_2018_Adopted_User_Friendly_Budget_e53f61.pdf` p.3: "Local Tax for Municipal Purposes -4.1901 ($1.753.864.83) $41.906.235.23 $40.1 52-370.40 $40.152.370.40" | 2 | differs: $39,813,388 (`undated_financial_2019_Adopted_Municipal_Budget_9dffd7.pdf` p.19) |
| 2019 | $40,597,138.75 | $41,357,138.45 | -759,999.70 (introduced figure read once) | +1.1% | `undated_financial_2019_Adopted_Municipal_Budget_9dffd7.pdf` p.66: "(a) $40,597,138.75 (item 2 below) for municipal purposes" | 1 | agrees ($40,597,138.75, 2020 budget p.45) |
| 2020 | $40,538,387.74 |  |  | -0.1% | `undated_financial_2020_Adopted_Municipal_Budget_128666.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 40,538,387.74" | 4 | agrees ($40,538,387.74, 2021 budget p.60) |
| 2021 | $40,344,648.08 | $42,575,827.08 | -2,231,179.00 | -0.5% | `undated_financial_2021_Adopted_Municipal_Budget_ae07bc.pdf` p.19: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 40,344,648.08" | 4 | agrees ($40,344,648.08, 2022 budget p.53) |
| 2022 | $41,174,190.78 | $41,791,190.78 | -617,000.00 | +2.1% | `undated_financial_2022_Adopted_Municipal_Budget_4fc457.pdf` p.4: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 41,174,190.78" | 2 | agrees ($41,174,190.78, 2023 budget p.51) |
| 2023 | $42,043,801.46 | $43,377,892.46 | -1,334,091.00 | +2.1% | `undated_financial_2023_Adopted_Municipal_Budget_663c7f.pdf` p.2: "(a) $42,043,801.46 (Item 2 below) for municipal purposes" | 6 | agrees ($42,043,801.46, 2024 budget p.42) |
| 2024 | $42,828,417.20 | $43,129,360.20 | -300,943.00 | +1.9% | `undated_financial_2024_Adopted_Municipal_Budget_c1bd9d.pdf` p.2: "(a) $42,828,417.20 (Item 2 below) for municipal purposes" | 6 | agrees ($42,828,417.20, 2025 budget p.34) |
| 2025 | $43,876,408.12 | $44,176,408.12 | -300,000.00 | +2.4% | `undated_financial_2025_Adopted_Municipal_Budget_b4cf49.pdf` p.14: "Reserve for Uncollected Taxes (Item 6(a), Sheet 11) 43,876,408.12" | 4 | agrees ($43,876,408.12, 2026 budget p.28) |
| 2026 | $47,024,396.68 | $47,024,396.68 | no change | +7.2% | `undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf` p.2: "(a) $47,024,396.68 (Item 2 below) for municipal purposes" | 6 |  |


From 2008 to 2026 the adopted levy went from $33,216,200.81 to $47,024,396.68 (+41.6%).

- 2011: no adopted budget is online; the 2012 budget prints 2011's amount as $36,698,347.74 beside line 07-190 (`undated_financial_2012_Adopted_Municipal_Budget_e96bf7.pdf` p.23).
- 2018: no full adopted budget with a readable levy line is on file; the adopted figure is read from the 2018 Adopted User Friendly Budget's revenue summary (`undated_financial_2018_Adopted_User_Friendly_Budget_e53f61.pdf` p.3), which prints the current year's amount twice, under Total Anticipated Revenue and again in the General Budget column. Where both documents are on file the two agree (2017 adopted, 2021 adopted, 2021 introduced, 2024 adopted, 2025 adopted, 2026 adopted).
- 2017: the 2017 Introduced User Friendly Municipal Budget's revenue summary prints $39,436,279.69 for "Local Tax for Municipal Purposes" (`undated_financial_2017_Introduced_User_Friendly_Municipal_Budget_6c58a0.pdf` p.4); the full introduced budget prints $39,184,374.69 (`undated_financial_2017_Introduced_Municipal_Budget_4cebc6.pdf` p.4). The table uses the full budget.

**The levy and the state levy cap.** From each budget's levy cap sheet: the 2% increase the cap allows, the increases the law lets a town add above it ("exclusions"), unused room carried from earlier years (the "cap bank"), and how far the adopted levy came in under the maximum. N.J.S.A. 40A:4-45.45(a)(2): a local unit that has not been granted a waiver under N.J.S.A. 40A:4-45.46 "may add to its adjusted tax levy in any one of the next three succeeding years, the amount of the difference between the maximum allowable amount to be raised by taxation ... and the actual amount to be raised by taxation". A blank cell: not printed on that year's sheet. Sheets before 2020 use another layout or are scans and were not read.

| Year | 2% increase | Health insurance | Pensions | Debt service | Capital improvements | Total exclusions | Cap bank used | Maximum allowed | Levy adopted | Over (under) the cap | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | $811,942.78 |  | $100,805.00 |  | $209,000.00 | $309,805.00 |  | $41,843,071.56 | $40,538,387.74 | ($1,304,683.82) | `undated_financial_2020_Adopted_Municipal_Budget_128666.pdf` p.8 |
| 2021 | $810,767.75 |  | $355,175.00 |  |  | $355,175.00 | $906,302.22 | $42,774,791.08 | $40,344,648.08 | ($2,430,143.00) | `undated_financial_2021_Adopted_Municipal_Budget_ae07bc.pdf` p.23 |
| 2022 | $806,892.96 | $182,265.00 | $194,961.00 |  |  | $377,226.00 | $384,356.00 | $41,948,852.64 | $41,174,190.78 | ($774,661.86) | `undated_financial_2022_Certified_Municipal_Budget_0bb84b.pdf` p.23 |
| 2023 | $821,283.82 | $1,247,833.00 | $305,805.00 |  |  | $1,663,638.00 |  | $43,678,239.21 | $42,043,801.46 | ($1,634,437.75) | `undated_financial_2023_Adopted_Municipal_Budget_663c7f.pdf` p.21 |
| 2024 | $838,676.03 | $432,967.00 | $161,307.00 | $171,384.00 |  | $875,658.00 | $1,779,356.64 | $42,828,417.20 | $42,828,417.20 | $0.00 | `undated_financial_2024_Adopted_Municipal_Budget_c1bd9d.pdf` p.25 |
| 2025 | $796,911.66 | $1,209,191.00 |  | $17,178.00 | $1,862,161.00 | $3,088,530.00 | $31,978.81 | $43,876,408.12 | $43,876,408.12 |  | `undated_financial_2025_Adopted_Municipal_Budget_b4cf49.pdf` p.18 |
| 2026 | $877,528.16 | $3,224,489.00 | $293,536.00 | $475,641.00 |  | $3,993,666.00 |  | $48,847,852.93 | $47,024,396.68 | ($1,823,456.25) | `undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf` p.12 |


**The whole property tax the Township bills, and the Township's part of it.** From each Annual Financial Statement: the total tax levy, the local school district tax, the county taxes, and the Township's own amount (municipal purposes plus the minimum library tax). The school and county amounts are set by those bodies, not by the Board of Commissioners. The parts do not add exactly to the total, which also carries added and omitted taxes. Statements that are scans, or whose lines could not be read, are left out.

| Year | Total tax levy | School district tax | County taxes | Township (municipal + library) | Township share | Source |
|---|---|---|---|---|---|---|
| 2009 | $98,917,056.38 | $47,290,245.50 | $16,990,770.86 | $34,347,174.61 | 34.7% | `undated_financial_2009_Annual_Financial_Statement_ece368.pdf` school tax p.28, county tax p.28, municipal and library p.28, total levy p.34 |
| 2010 | $104,053,409.46 | $49,130,849.50 | $17,788,642.13 | $36,868,382.79 | 35.4% | `undated_financial_2010_Annual_Financial_Statement_8f8e6a.pdf` school tax p.27, county tax p.27, municipal and library p.27, total levy p.33 |
| 2011 | $106,928,357.85 | $50,584,373.50 |  | $38,070,506.74 | 35.6% | `undated_financial_2011_Annual_Financial_Statement_c984a4.pdf` school tax p.28, municipal and library p.28, total levy p.33 |
| 2012 |  | $51,536,264.50 | $17,859,348.99 | $38,004,455.00 |  | `undated_financial_2012_Annual_Financial_Statement_9a6f79.pdf` school tax p.28, county tax p.28, municipal and library p.28 |
| 2013 | $110,219,573.17 |  | $18,420,540.58 |  |  | `undated_financial_2013_Annual_Financial_Statement_9607e4.pdf` county tax p.28, total levy p.35 |
| 2014 | $109,313,765.36 | $52,081,835.00 | $18,541,216.09 | $38,379,597.11 | 35.1% | `undated_financial_2014_Annual_Financial_Statement_7986ae.pdf` school tax p.28, county tax p.28, municipal and library p.28, total levy p.34 |
| 2015 | $107,713,131.97 | $51,689,491.00 | $17,612,513.14 | $38,121,037.00 | 35.4% | `undated_financial_2015_Annual_Financial_Statement_ee6a29.pdf` school tax p.28, county tax p.28, municipal and library p.28, total levy p.34 |
| 2016 | $109,812,924.43 | $52,686,922.00 | $17,896,525.02 | $38,879,350.00 | 35.4% | `undated_financial_2016_Annual_Financial_Statement_3c97f3.pdf` school tax p.27, county tax p.27, municipal and library p.27, total levy p.33 |
| 2018 | $114,992,667.00 | $55,462,637.91 | $18,246,722.68 | $41,052,330.05 | 35.7% | `undated_financial_2018_Annual_Financial_Statement_d4215c.pdf` school tax p.23, county tax p.23, municipal and library p.23, total levy p.29 |
| 2021 | $125,287,395.39 | $62,967,077.00 | $20,333,395.15 | $41,744,711.00 | 33.3% | `undated_financial_2021_Annual_Financial_Statement_e8895d.pdf` school tax p.34, county tax p.34, municipal and library p.34, total levy p.41 |
| 2022 | $126,168,727.57 | $63,098,916.00 | $20,206,096.47 | $42,627,975.16 | 33.8% | `undated_financial_2022_Annual_Financial_Statement_f7bd52.pdf` school tax p.34, county tax p.34, municipal and library p.34, total levy p.41 |
| 2023 | $128,372,094.18 | $64,222,239.00 | $20,146,959.74 | $43,607,062.00 | 34.0% | `undated_financial_2023_Annual_Financial_Statement_37749a.pdf` school tax p.34, county tax p.34, municipal and library p.34, total levy p.41 |
| 2024 | $130,907,768.69 | $66,349,584.00 | $19,717,694.96 | $44,538,284.70 | 34.0% | `undated_financial_2024_Annual_Financial_Statement_704e0a.pdf` school tax p.34, county tax p.34, municipal and library p.34, total levy p.41 |
| 2025 | $134,482,284.28 | $68,754,968.00 | $19,746,545.99 | $45,728,221.22 | 34.0% | `undated_financial_2025_Annual_Financial_Statement_4d6b0f.pdf` school tax p.35, county tax p.35, municipal and library p.35, total levy p.42 |


Read only once in its document (the scanned text is poor; check the cited page): 2013 introduced, 2014 introduced, 2018 introduced, 2019 adopted, 2019 introduced.

### 6.12 Bill-list payments made out to Board members by name

The bill lists print a payee and an amount, never what a payment is for. These are the lines whose payee is printed as the name of a current or former commissioner (first and last name, with or without the middle initial). The lists give no address, so a payee of the same name may be another person: these are name matches. Every line, with its P.O. number, file and page, is in `reports/member_payments.csv`.

| Member (name match) | Payee as printed | Lines | Total ($) | First list | Last list | Department column | Months |
|---|---|---|---|---|---|---|---|
| Mauro G. Tucci | MAURO TUCCI | 18 | 86,328.00 | 2018-06-07 | 2026-12-01 | Parks and Public Property | Dec ×9, Jun ×8, Jul ×1 |
| Steven L. Rogers | STEVEN ROGERS | 22 | 20,493.70 | 2016-12-06 | 2026-12-01 | Parks and Public Property; Public Safety | Dec ×11, Jun ×9, Mar ×1, Jul ×1 |
| Joanne Cocchiola | JOANNE COCCHIOLA | 2 | 9,401.63 | 2019-12-03 | 2025-08-05 | Parks and Public Property; Public Safety | Dec ×1, Aug ×1 |
| Peter C. Scarpelli | PETER SCARPELLI | 6 | 8,217.60 | 2016-07-05 | 2018-12-18 | Parks and Public Property | Dec ×3, Jul ×2, Aug ×1 |
| Alphonse Petracco | ALPHONSE PETRACCO | 1 | 1,474.30 | 2025-08-05 | 2025-08-05 | Public Safety | Aug ×1 |
| Thomas J. Evans | THOMAS J. EVANS | 5 | 344.84 | 2018-11-07 | 2025-12-02 | Revenue and Finance | Nov ×1, Oct ×1, Mar ×1, Aug ×1, Dec ×1 |
| Thomas J. Evans | TOM EVANS | 1 | 163.08 | 2023-11-09 | 2023-11-09 | Revenue and Finance | Nov ×1 |
| Thomas J. Evans | THOMAS EVANS | 2 | 109.71 | 2016-10-04 | 2016-12-20 | Revenue and Finance | Oct ×1, Dec ×1 |

What the Township's own records say such payments are:

- The Township Code, Chapter 127 as re-adopted by Ordinance 3496 (adopted 2022-09-06): "§ 127-32 Medicare premium reimbursement. A. All active and qualifying retired employees and spouses covered under the Federal Medicare Program will receive a refund of the amount paid for timely enrollment in semiannually. All refunds will be made payable to the employee." (`2022-09-06_ordinance_BOC_Ord_3496_Adopt_eb698e.pdf` p.10)
- The same Code's Article VIII, 'Health Benefits for Retired Employees', § 127-31: "C. This provision shall apply to elected municipal officials who have retired and reached the age of 62 years. The elected municipal officials shall be eligible for, pursuant to N.J.S.A. 40A:10-23, the state health benefits plan or an equivalent. [Added 1-16-2001 by Ord. No. 2660]" (`2022-09-06_ordinance_BOC_Ord_3496_Adopt_eb698e.pdf` p.10)
- On 2021-12-07 a resident asked Mayor Tucci what a payment of about $6,500 to him on that night's list was for (P.O. 21-03258, $6,550.80): "MAYOR TUCCI: Yeah. I believe it's a Medicare reimbursement that all township employees or retirees do in fact receives, and depending on what your income is, there are different levels of reimbursement." (`2021-12-07_minutes_BOC_Minutes_-_12-7-21_65aa32.pdf` p.7) and, on the next page, "It goes by your income, all right, and it's adjusted accordingly by the Social Security Administration, and there's documentation that is in fact submitted." (`2021-12-07_minutes_BOC_Minutes_-_12-7-21_65aa32.pdf` p.8)
- On 2009-07-07 (typed minutes): "Mr. Moore asked Commissioner Tucci why there were two items on the bill list payable to Mr. Scarpelli, Commissioner Tucci responded that they are probably re-imbursements for Medicare part B and health insurance for two months." (`2009-07-07_minutes_Minutes_aeef9a.pdf` p.12)

Set beside Medicare's standard monthly Part B premium (CMS: $170.10 in 2022, $164.90 in 2023, $174.70 in 2024, $185.00 in 2025, $202.90 in 2026; [1](https://www.cms.gov/newsroom/fact-sheets/2023-medicare-parts-b-premiums-and-deductibles-2023-medicare-part-d-income-related-monthly), [2](https://www.cms.gov/newsroom/fact-sheets/2025-medicare-parts-b-premiums-and-deductibles), [3](https://www.cms.gov/newsroom/fact-sheets/2026-medicare-parts-b-premiums-deductibles)):

- Steven L. Rogers ('STEVEN ROGERS'): of 10 lines from 2022 to 2026, 10 equal six months of that year's standard premium.
- Mauro G. Tucci ('MAURO TUCCI'): of 10 lines from 2022 to 2026, 2 equal twelve months of it (six months for two people).

Amounts above the standard premium fit what Mayor Tucci said on 2021-12-07, that the reimbursement goes by income; the online record holds neither the premium notices he said are submitted nor the purchase orders, so how each amount was worked out is not shown.

Lines printed inside a run of payments to named people:

- 2018-12-04: 'MAURO TUCCI' $8,996.00 (Parks and Public Property, P.O. 18-03659) is one of 11 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($211,003.07, P.O. 18-03653) on that list (`2018-12-04_bill_list_Bill_List_d3308b.pdf` p.7); the list does not say what the run is for.
- 2020-12-01: 'STEVEN ROGERS' $855.60 (Parks and Public Property, P.O. 20-03389) is one of 11 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($129,691.86, P.O. 20-03379) on that list (`2020-12-01_bill_list_BIll_List_4ae510.pdf` p.5); the list does not say what the run is for.
- 2022-12-06: 'STEVEN ROGERS' $1,020.60 (Parks and Public Property, P.O. 22-03747) is one of 12 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($188,020.06, P.O. 22-03743) on that list (`2022-12-06_bill_list_BOC_Bill_List_-_12-6-22_42212f.pdf` p.7); the list does not say what the run is for.
- 2025-08-05: 'THOMAS J. EVANS' $39.86 (Revenue and Finance, P.O. 25-02475) is one of 134 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($294,539.92, P.O. 25-02431) on that list (`2025-08-05_bill_list_BOC_Bill_List_-_8-5-25_ebf328.pdf` p.3); the list does not say what the run is for.
- 2025-08-05: 'JOANNE COCCHIOLA' $9,301.63 (Public Safety, P.O. 25-02458) is one of 134 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($294,539.92, P.O. 25-02431) on that list (`2025-08-05_bill_list_BOC_Bill_List_-_8-5-25_ebf328.pdf` p.5); the list does not say what the run is for.
- 2025-08-05: 'ALPHONSE PETRACCO' $1,474.30 (Public Safety, P.O. 25-02526) is one of 134 lines to payees printed as people's names that follow 'NJSHBP-RETIREE' ($294,539.92, P.O. 25-02431) on that list (`2025-08-05_bill_list_BOC_Bill_List_-_8-5-25_ebf328.pdf` p.6); the list does not say what the run is for.

Not in the online record: what each line pays for, and whether the Code's 'employees' and 'elected municipal officials' cover each payee. An OPRA request for the purchase orders listed in `reports/member_payments.csv`, with their supporting documents, would answer it.


### 6.13 Financial disclosure statements (outside record supplied by the user)

Statements filed under the Local Government Ethics Law, as the form says: "This Financial Disclosure Statement is required annually of all local government officers in accordance with N.J.S.A. 40A:9-22.1 et seq., the Local Government Ethics Law." The user downloaded **19** files from the Division of Local Government Services' public search (205 statements); **129** statements list a Nutley position (89 filers, years of service 2020–2026) and are kept, each once. Each is cited by its FDS number, the user's file and its page. Not printed here: the names of dependent children; DLGS's public copy already withholds addresses under Daniel's Law. Only the statements in the user's files are here, so a year missing below was not among them.

The commissioners' own statements (Section A: sources of income over $2,000; D: business organisations in which an interest was held; E: real property in New Jersey, by municipality):

| Member | Year | FDS no. | Filed | Positions listed | A. Income sources | D. Business interests | E. Property | File |
|---|---|---|---|---|---|---|---|---|
| EVANS | 2020 | 191054 | 2020-04-01 | Class III Member (Planning Board); Commissioner (Township of Nutley) | Township of Nutley (Self); PricewaterhouseCoopers LLC (Self) | none | Nutley (Essex) ×2; Ocean Twp. (Ocean) | `FDSFiles_18.pdf` pp.4-6 |
| EVANS | 2026 | 376370 | 2026-04-15 | Revenue & Finance Director (Township of Nutley) | Township of Nutley (Self); PricewaterhouseCoopers LLC (Self) | none | Nutley (Essex) ×2; Ocean Twp. (Ocean) | `FDSFiles_11.pdf` pp.29-31 |
| KELLY | 2021 | 228373 | 2021-04-30 | Commissioner (Township Of Nutley) | Job (Self) ×2; Landlord (Self) | none | Nutley (Essex) ×2 | `FDSFiles_6.pdf` pp.1-2 |
| KELLY | 2022 | 255923 | 2022-04-16 | Commissioner (Township Of Nutley) | Job (Self) ×3 | none | Nutley (Essex) ×3 | `FDSFiles_5.pdf` pp.1-3 |
| KELLY | 2023 | 300838 | 2023-05-23 | Commissioner (Township Of Nutley) | Job (Self) ×3 | none | Nutley (Essex) | `FDSFiles_4.pdf` pp.1-3 |
| KELLY | 2024 | 328560 | 2024-04-30 | Public Affairs Director (Township Of Nutley) | Job (Self) ×3 | none | Nutley (Essex) | `FDSFiles_3.pdf` pp.1-3 |
| KELLY | 2025 | 342188 | 2025-04-07 | Public Affairs Director /Mayor (Township Of Nutley); Class I Member (Planning Board) | Job (Self) ×3; Job (Spouse) | none | Nutley (Essex) | `FDSFiles_9.pdf` pp.1-3 |
| KELLY | 2026 | 389658 | 2026-05-01 | Public Affairs Director /Mayor (Township Of Nutley); Class I Member (Planning Board) | Job (Self) ×3; Job (Spouse) | none | Nutley (Essex) | `FDSFiles.pdf` pp.1-3 |
| PETRACCO | 2020 | 210853 | 2020-05-13 | Commissioner (Township of Nutley) | Petracco and Sons Deli (Self); Rental (Self) ×3 | Petracco and Sons Deli (Self) | Nutley (Essex) ×3; Lyndhurst (Bergen) | `FDSFiles_19.pdf` pp.52-54 |
| PETRACCO | 2026 | 377827 | 2026-04-16 | Public Safety Director (Township of Nutley) | Petracco and Sons Deli (Self) ×2; Rental (Self) ×3 | Petracco and Sons Deli (Self) | Nutley (Essex) ×3; Lyndhurst (Bergen) | `FDSFiles_13.pdf` pp.41-43 |
| SCARPELLI | 2020 | 209069 | 2020-04-30 | Commissioner/Mayor (Township of Nutley) | Township of Nutley (Self); County of Essex (Self); Dr. Joseph P. Scarpelli (Self) | none | Nutley (Essex) | `FDSFiles_19.pdf` pp.45-46 |
| SCARPELLI | 2026 | 370892 | 2026-04-07 | Public Works Director (Township of Nutley) | Township of Nutley (Self); County of Essex (Self); Dr. Joseph P. Scarpelli (Self) | none | Nutley (Essex) | `FDSFiles_10.pdf` pp.4-6 |
| TUCCI | 2020 | 208867 | 2020-04-30 | Fund Commissioner (Suburban Essex Joint Insurance Fund); Commissioner (Township of Nutley) | Township of Nutley (Self); NECHN (Self); State of NJ PERS (Self); Nutley Pool and Spa (Self); Nutley BOE (Spouse); Social Security (Self); Social Security (Spouse) | Newark Pool Co. DBA Nutley Pool and Spa (Self) | Nutley (Essex) ×4; Stafford (Ocean) | `FDSFiles_20.pdf` pp.9-11 |

Where the form asks, in Section A, to "List the name and address of each source of income, earned and unearned, which you received in excess of $2,000", some lines give a kind of income rather than the source's name: KELLY: 2021 (FDS 228373, `FDSFiles_6.pdf` p.1: 'Job' ×2, 'Landlord'), 2022 (FDS 255923, `FDSFiles_5.pdf` p.1: 'Job' ×3), 2023 (FDS 300838, `FDSFiles_4.pdf` p.1: 'Job' ×3), 2024 (FDS 328560, `FDSFiles_3.pdf` p.1: 'Job' ×3), 2025 (FDS 342188, `FDSFiles_9.pdf` p.1: 'Job' ×4), 2026 (FDS 389658, `FDSFiles.pdf` p.1: 'Job' ×4); PETRACCO: 2020 (FDS 210853, `FDSFiles_19.pdf` p.52: 'Rental' ×3), 2026 (FDS 377827, `FDSFiles_13.pdf` p.41: 'Rental' ×3). The statements show what was filed; whether the Local Finance Board accepted or questioned any entry is not in these files.


Organisations named on any of the Nutley statements (other than governments and public bodies) that also appear as a Township payee on the bill lists, or as a campaign donor or donors' employer in the ELEC file: **25**. These are name matches (punctuation, 'LLC', 'Inc.' and a plural 's' ignored); filers other than commissioners are shown by position, not name, and donors are never named.

| Organisation (as disclosed) | Section | Self/Spouse | Commissioner | Filer's positions | Year | FDS no. | File | Township payee | Campaign donors | Named in agenda resolutions |
|---|---|---|---|---|---|---|---|---|---|---|
| PricewaterhouseCoopers LLC | income source | Self | EVANS | Planning Board: Class III Member; Township of Nutley: Commissioner | 2020 | 191054 | `FDSFiles_18.pdf` p.4 |  | as donors' employer ('PRICEWATERHOUSECOOPERS LLP'): 3 contributions, $3,400.00, to EVANS, 2009-05-19 to 2015-04-10 |  |
| McCarter & English, LLP | income source | Self | (not a commissioner) | Library Board of Trustees: Trustee | 2020 | 192305 | `FDSFiles_19.pdf` p.5 | 'McCARTER & ENGLISH LLP': 2 lines, $15,731.86, 2021-02-02 to 2026-03-17 | as donors' employer ('MCCARTER ENGLISH'): 5 contributions, $700.00, to SCARPELLI, 2015-11-14 to 2024-04-30 |  |
| ABC Studios | income source | Self | (not a commissioner) | Nutley Historic Perservation Committee: Alternate 1 member | 2020 | 192528 | `FDSFiles_18.pdf` p.7 | 'ABC, INC DBA ABC STUDIOS': 1 lines, $5,000.00, 2020-02-04 to 2020-02-04 |  | 1 agenda resolution, 2019-12-17 to 2019-12-17; first: RES 338-19 'Authorize the Treasurer to refund a filming performance bond deposit in the amount of $5,000.00 to ABC Studios' |
| Global sheet metal | income source | Self | (not a commissioner) | Zoning Board of Adjustments: Member | 2020 | 194327 | `FDSFiles_20.pdf` p.5 |  | as donors' employer ('GLOBAL SHEET METAL'): 1 contribution, $500.00, to TUCCI, 2019-02-27 to 2019-02-27 |  |
| Proponent Federal Credit Union | income source | Self | (not a commissioner) | Nutley Public Library Board: President/Trustee | 2020 | 197865 | `FDSFiles_19.pdf` p.20 | 'PROPONENT FEDERAL CREDIT UNION': 3 lines, $119,252.85, 2023-03-07 to 2025-05-06 |  | 1 agenda resolution, 2023-02-21 to 2023-02-21; first: RES 57-23 'Authorize Treasurer to release of the Performance Cash Bond, Performance Surety Cash Bond and the Safety & St…' |
| Bruno & Ferraro, Esqs. | income source | Self | (not a commissioner) | Township Of Nutley: Public Defender | 2020 | 200621 | `FDSFiles_18.pdf` p.33 | 'BRUNO AND FERRARO ESQUIRES': 4 lines, $14,271.00, 2024-02-20 to 2026-12-01 | as organisation ('BRUNO & FERRARO'): 1 contribution, $300.00, to PETRACCO, 2023-10-19 to 2023-10-19 | 3 agenda resolutions, 2024-10-15 to 2026-10-20; first: RES 300-24 'Authorize contract for professional legal services / Outside litigation counsel with Bruno and Ferraro, Esqs.…' |
| The Delgen Press, Inc. | income source | Self | (not a commissioner) | Zoning Board of Adjustments: Member | 2020 | 202824 | `FDSFiles_20.pdf` p.7 | 'THE DELGEN PRESS': 368 lines, $173,218.50, 2016-01-19 to 2026-12-01 |  |  |
| Newark Pool Co. DBA Nutley Pool and Spa | business interest | Self | TUCCI | Suburban Essex Joint Insurance Fund: Fund Commissioner; Township of Nutley: Commissioner | 2020 | 208867 | `FDSFiles_20.pdf` p.10 |  | as donors' employer ('NEWARK POOLS LLC'): 7 contributions, $4,235.00, to TUCCI, 2012-05-10 to 2016-02-03 |  |
| Anthony Santasieri | income source | Spouse | (not a commissioner) | Planning Board: Recording Secretary | 2020 | 210553 | `FDSFiles_19.pdf` p.49 | 'ANTHONY SANTASIERI': 7 lines, $1,182.88, 2022-08-16 to 2026-01-20 |  |  |
| Genova Burns LLC | income source | Self | (not a commissioner) | Rent Leveling Board: Board Attorney | 2020 | 211392 | `FDSFiles_18.pdf` p.46 | 'GENOVA BURNS LLC': 18 lines, $35,859.93, 2019-02-19 to 2022-02-01 |  | 3 agenda resolutions, 2018-12-04 to 2021-03-16; first: RES 279-18 'Authorize execution of professional service contract with Genova Burns, LLC / Legal Counsel Services / Norfol…' |
| Dynamic Municipal Consulting LLC | income source | Self | (not a commissioner) | Revenue & Finance Department Township of Nutley: Qualified Purchasing Agent; Municipal: Municipal Clerk; Administration: Municipal Clerk; Administration: Qualified Purchasing Agent | 2026 | 363583 | `FDSFiles_11.pdf` p.1 | 'DYNAMIC MUNICIPAL CONSULTING': 14 lines, $20,250.00, 2025-10-21 to 2026-12-01 |  | 1 agenda resolution, 2026-10-20 to 2026-10-20; first: RES 275-26 'Re-appoint Denise Cafone of Dynamic Municipal Consulting, LLC as the Township Qualified Purchasing Agent / No…' |
| Anthony Santasieri | income source | Spouse | (not a commissioner) | Planning Board: Recording Secretary | 2026 | 365779 | `FDSFiles_13.pdf` p.4 | 'ANTHONY SANTASIERI': 7 lines, $1,182.88, 2022-08-16 to 2026-01-20 |  |  |
| Gaccione Pomaco, P.C. | income source | Self | (not a commissioner) | Attorney; Zoning Board of Adjustments: Zoning Board of Adjustments Attorney | 2026 | 365887 | `FDSFiles_12.pdf` p.1 | 'GACCIONE POMACO, PC': 18 lines, $24,709.50, 2023-11-09 to 2026-09-01 | as donors' employer ('GACCIONE POMACO PC'): 3 contributions, $900.00, to TUCCI, 2012-04-10 to 2012-04-10 | 6 agenda resolutions, 2023-08-15 to 2026-12-15; first: RES 168-23 'Award of non-fair and non-open contract to the Law Firm of Gaccione & Pomaco, P.C., One Boland Drive, Suite 1…' |
| Diana Powell McGovern | business interest | Self | (not a commissioner) | Attorney; Zoning Board of Adjustments: Zoning Board of Adjustments Attorney | 2026 | 365887 | `FDSFiles_12.pdf` p.2 | 'DIANA POWELL MCGOVERN ESQ': 1 lines, $225.00, 2021-12-21 to 2021-12-21 |  |  |
| The Delgen Press, Inc. | income source | Self | (not a commissioner) | Zoning Board of Adjustments: Member | 2026 | 368142 | `FDSFiles_13.pdf` p.10 | 'THE DELGEN PRESS': 368 lines, $173,218.50, 2016-01-19 to 2026-12-01 |  |  |
| Bruno & Ferraro LLP | income source | Self | (not a commissioner) | Township of Nutley: Municipal Attorney; Borough of Rutherford: Borough Attorney | 2026 | 370138 | `FDSFiles_11.pdf` p.15 | 'BRUNO AND FERRARO ESQUIRES': 4 lines, $14,271.00, 2024-02-20 to 2026-12-01 | as organisation ('BRUNO & FERRARO'): 1 contribution, $300.00, to PETRACCO, 2023-10-19 to 2023-10-19 | 3 agenda resolutions, 2024-10-15 to 2026-10-20; first: RES 300-24 'Authorize contract for professional legal services / Outside litigation counsel with Bruno and Ferraro, Esqs.…' |
| PricewaterhouseCoopers LLC | income source | Self | EVANS | Township of Nutley: Revenue & Finance Director | 2026 | 376370 | `FDSFiles_11.pdf` p.29 |  | as donors' employer ('PRICEWATERHOUSECOOPERS LLP'): 3 contributions, $3,400.00, to EVANS, 2009-05-19 to 2015-04-10 |  |
| UPS | income source | Spouse | (not a commissioner) | Historic Preservation Committee: Class C Member Vice Chairperson | 2026 | 377844 | `FDSFiles_11.pdf` p.41 | 'UPS': 28 lines, $751.29, 2016-01-19 to 2017-12-19 |  |  |
| Genova Burns LLC | income source | Self | (not a commissioner) | Rent Leveling Board: Rent Leveling Board Attorney | 2026 | 387123 | `FDSFiles_12.pdf` p.47 | 'GENOVA BURNS LLC': 18 lines, $35,859.93, 2019-02-19 to 2022-02-01 |  | 3 agenda resolutions, 2018-12-04 to 2021-03-16; first: RES 279-18 'Authorize execution of professional service contract with Genova Burns, LLC / Legal Counsel Services / Norfol…' |
| TD Bank | business interest | Self | (not a commissioner) | Zoning Board of Adjustments: Alternate 2 | 2026 | 391009 | `FDSFiles_11.pdf` p.63 | 'TD BANK': 1 lines, $1,298,846.11, 2022-04-05 to 2022-04-05 |  | 2 agenda resolutions, 2016-05-17 to 2020-05-19; first: RES 140-16 'TD Bank/Specimen Signature' |
| Artistic Fence Co. | income source | Self | (not a commissioner) | Zoning Board of Adjustment: Member | 2026 | 391109 | `FDSFiles_11.pdf` p.68 | 'ARTISTIC FENCE COMPANY': 48 lines, $32,076.77, 2018-11-20 to 2026-12-01 | as donors' employer ('ARTISTIC FENCE CO'): 1 contribution, $250.00, to TUCCI, 2024-04-09 to 2024-04-09 |  |
| Artistic Fence Co | business interest | Self | (not a commissioner) | Zoning Board of Adjustment: Member | 2026 | 391109 | `FDSFiles_11.pdf` p.69 | 'ARTISTIC FENCE COMPANY': 48 lines, $32,076.77, 2018-11-20 to 2026-12-01 | as donors' employer ('ARTISTIC FENCE CO'): 1 contribution, $250.00, to TUCCI, 2024-04-09 to 2024-04-09 |  |
| Anthony Santasieri | income source | Spouse | (not a commissioner) | Planning Board: Recording Secretary; Planning Board: Recording Secretary | 2026 | 391242 | `FDSFiles_13.pdf` p.57 | 'ANTHONY SANTASIERI': 7 lines, $1,182.88, 2022-08-16 to 2026-01-20 |  |  |
| Clara Maass Medical Center | income source | Spouse | (not a commissioner) | Planning Board & Zoning Board of Adjustments: Engineer PE, LEED Green Associate | 2026 | 391894 | `FDSFiles_13.pdf` p.66 |  | as donors' employer ('CLARA MAASS MEDICAL CENTER'): 2 contributions, $650.00, to KELLY, 2014-08-14 to 2016-05-04 |  |
| Pennoni Associates | income source | Self | (not a commissioner) | Planning Board & Zoning Board of Adjustments: Engineer PE, LEED Green Associate | 2026 | 391894 | `FDSFiles_13.pdf` p.66 | 'PENNONI ASSOCIATES INC': 650 lines, $2,067,871.32, 2016-03-15 to 2026-12-01 |  | 24 agenda resolutions, 2011-02-01 to 2026-12-15; first: RES 20-11 'Award Non-Fair & Open Contract/Pennoni Associates, Inc./Engineering Consultant/January 1, 2011 - December 31,…' |

A firm a board's attorney, engineer or purchasing agent works through is paid by the Township under that appointment, which the agenda column shows where the agendas name it (for example the Qualified Purchasing Agent's contract with Dynamic Municipal Consulting, LLC). A match with no such entry is one to check in the Clerk's contract files.


### 6.14 The Township's own statements (news releases on nutleynj.org)

The Township's News pages list **576** posts, published 2015-12-03 to 2026-11-27; each is stored once (0 re-posted with the same text were not added again). **364** concern Board business (the Board, a commissioner, a measure, the budget, taxes, redevelopment or litigation); the rest are notices such as weather alerts and events. A news release is the Township's statement, not a Board action: a vote or an adoption is shown by the Board's own records, cited elsewhere in this report.


**Board meetings (Sunshine notices, special meetings, reorganization)**: 40 posts.

| Published | Title (as posted) | File |
|---|---|---|
| 2019-10-29 | SUNSHINE NOTICE: Notice of Potential Quorum of the Governing Body - Wednesday, November 6, 2019 | `2019-10-29_news_7256.html` |
| 2021-11-09 | Sunshine Notice - Date Change of a Regularly Scheduled Meeting of the Board of Commissioners | `2021-11-09_news_13706.html` |
| 2021-12-04 | Nutley Township Recognizes Officers, Citizens for Saving Trapped Driver | `2021-12-04_news_13895.html` |
| 2022-01-05 | Sunshine Notice: Time Change of a Regular Scheduled Meeting of the Board of Commissioners | `2022-01-05_news_14104.html` |
| 2022-01-08 | Sunshine Notice: Special Meeting for Zoning Board of Adjustment | `2022-01-08_news_14127.html` |
| 2022-01-08 | Sunshine Notice: Planning Board Meeting to be Conducted Remotely via ZOOM | `2022-01-08_news_14128.html` |
| 2022-01-08 | Sunshine Notice: Zoning Board of Adjustment Meeting to be Conducted via ZOOM | `2022-01-08_news_14129.html` |
| 2022-01-20 | Sunshine Notice: Board of Commissioners ZOOM Notice | `2022-01-20_news_14220.html` |
| 2022-02-02 | Sunshine Notice: Special Meeting for Zoning Board of Adjustment | `2022-02-02_news_14322.html` |
| 2022-02-22 | Sunshine Notice: Joint Meeting of the Planning Board, Zoning Board of Adjustment, Board of Education and the Board of Commissioners | `2022-02-22_news_14426.html` |
| 2022-03-21 | Sunshine Notice: Board of Commissioners 2022 Budget Workshop Meeting | `2022-03-21_news_14596.html` |
| 2022-05-05 | Mayor Tucci Looks Back | `2022-05-05_news_15016.html` |
| 2022-05-13 | Sunshine Notice: Date Change of a Regular Scheduled Meeting of the Board of Commissioners | `2022-05-13_news_15002.html` |
| 2022-05-18 | Township of Nutley Swears in Mayor Scarpelli | `2022-05-18_news_15017.html` |
| 2022-11-03 | Sunshine Notice: Tuesday, November 15 Board of Commissioners Meeting moved to Monday, November 14 at 1:00pm | `2022-11-03_news_16123.html` |
| 2022-11-29 | Sunshine Notice: Special Meeting of the Planning Board - Wednesday, December 14, 2022 | `2022-11-29_news_16245.html` |
| 2023-06-09 | Sunshine Notice: Date Change of July 5, 2023 Board of Commissioners Meeting | `2023-06-09_news_17385.html` |
| 2023-08-07 | Nutley Resident Russell Ballou Represents Town, State in Washington, D.C. as JDRF Youth Ambassador | `2023-08-07_news_17792.html` |
| 2024-01-11 | Sunshine Notice: Joint Meeting of the Board of Education and the Board of Commissioners - Monday, January 22, 2024 | `2024-01-11_news_18593.html` |
| 2024-03-20 | Commissioner Tucci, BOC Honors Nutley Cheer Team, Wrestlers | `2024-03-20_news_18967.html` |
| 2024-05-09 | 2024 Budget Workshop Meeting Sunshine Notice | `2024-05-09_news_19276.html` |
| 2024-11-25 | Special BOC Executive Session Meeting - Tuesday, December 10, 2024 @ 11am | `2024-11-25_news_20363.html` |
| 2025-01-29 | Sunshine Notice: Joint Meeting of the Planning Board, Zoning Board of Adjustment, Board of Education and Board of Commissioners | `2025-01-29_news_20676.html` |
| 2025-02-24 | Sunshine Notice: Board of Commissioners 2025 Budget Workshop Meeting | `2025-02-24_news_20778.html` |
| 2025-03-06 | Nutley Proclaims March 6th Black Balloon Day in Remembrance of Lives Lost to Overdose | `2025-03-06_news_20894.html` |
| 2025-03-20 | Nutley Honors New Jersey Governor’s Award Winner Alexis Hamlin | `2025-03-20_news_20896.html` |
| 2025-05-14 | Commissioner Evans Introduces Nutley Township Municipal Budget at BOC Meeting | `2025-05-14_news_21198.html` |
| 2025-06-18 | Prism/ON3 Developers Agree to Withdraw Truck Depot Proposal | `2025-06-18_news_21307.html` |
| 2025-06-19 | Township of Nutley Proclaims June PRIDE Month | `2025-06-19_news_21309.html` |
| 2025-09-02 | Nutley Township and Public Schools Partner to Open Early Childhood Center for 2025-26 School Year | `2025-09-02_news_21625.html` |
| 2025-09-08 | Sunshine Notice: BOC Executive Session - Tuesday, September 16, 2025 @ 6:00pm | `2025-09-08_news_21648.html` |
| 2025-11-07 | Sunshine Notice: Time Change of a Regularly Scheduled Meeting of the Board of Commissioners | `2025-11-07_news_21908.html` |
| 2026-01-12 | Sunshine Notice: Board of Commissioners Executive Session Meeting - Tuesday, January 20, 2026 @ 6pm | `2026-01-12_news_22139.html` |
| 2026-03-04 | Mayor John V. Kelly III and Commissioner Alphonse Petracco Host Black Balloon Day at Board of Commissioner Meeting | `2026-03-04_news_22397.html` |
| 2026-05-08 | Township of Nutley Maintains Strong Financial Position While Managing Cost Increases in 2026 Budget | `2026-05-08_news_22772.html` |
| 2026-06-18 | Mayor Kelly Presents Nutley Township with Flag from Iraq Tour of Duty | `2026-06-18_news_22878.html` |
| 2026-06-23 | Township of Nutley Recognizes NHS Educator Prudence Soobrattie | `2026-06-23_news_22880.html` |
| 2026-11-10 | Nutley Unveils Newly Renovated Commission Chambers at Town Hall | `2026-11-10_news_23494.html` |
| 2026-11-20 | Sunshine Notice - Special Board of Commissioners Meeting - Monday, November 23, 2026 @ 9:30am | `2026-11-20_news_23542.html` |
| 2026-11-23 | Sunshine Notice - Board of Commissioners Special Meeting - Thursday, December 3, 2026 @ 9:30am | `2026-11-23_news_23555.html` |


**Litigation, appeals and settlements**: 8 posts.

| Published | Title (as posted) | File |
|---|---|---|
| 2021-11-16 | ON3 Fiction vs. Fact | `2021-11-16_news_13763.html` |
| 2022-02-24 | Alan Genitempo Appointed Municipal Court Judge | `2022-02-24_news_14444.html` |
| 2023-01-24 | 2023 Nutley State of the Township Address | `2023-01-24_news_16532.html` |
| 2024-05-02 | Commissioner Tucci Announces Pickleball Court Expansion, Tennis Court Renovation | `2024-05-02_news_19245.html` |
| 2025-01-03 | Nutley Disputes ON3 Developer's Claims, Vows to Fight Plans for Truck Depot | `2025-01-03_news_20574.html` |
| 2025-03-06 | Nutley Appeals Court Order Supporting Developer's Plans for Kingland St. Truck Terminal | `2025-03-06_news_20893.html` |
| 2025-06-10 | Prism/ON3 Postpones Truck Depot Proposal, BOC Agrees to Settle Development and Legal Disputes | `2025-06-10_news_21305.html` |
| 2026-09-25 | Board of Commissioners FAQ on Potential Data Center | `2026-09-25_news_23273.html` |


**Redevelopment, PILOTs and land use**: 26 posts.

| Published | Title (as posted) | File |
|---|---|---|
| 2019-10-29 | SUNSHINE NOTICE: Notice of Potential Quorum of the Governing Body - Wednesday, November 6, 2019 | `2019-10-29_news_7256.html` |
| 2020-12-03 | Open Letter from Mayor Tucci to Nutley Residents Regarding ON3 Redevelopment Project | `2020-12-03_news_10850.html` |
| 2021-04-30 | NJ Transit Launches NJT Rewards Program | `2021-04-30_news_12109.html` |
| 2021-07-01 | Request for Expressions of Interest in the Redevelopment of a Portion of Block 3100 Redevelopment Plan Area | `2021-07-01_news_12621.html` |
| 2021-11-09 | Township of Nutley Moves to Authorize Obtaining Roche Property | `2021-11-09_news_13709.html` |
| 2021-11-16 | ON3 Fiction vs. Fact | `2021-11-16_news_13763.html` |
| 2022-01-08 | Sunshine Notice: Special Meeting for Zoning Board of Adjustment | `2022-01-08_news_14127.html` |
| 2022-01-08 | Sunshine Notice: Planning Board Meeting to be Conducted Remotely via ZOOM | `2022-01-08_news_14128.html` |
| 2022-01-08 | Sunshine Notice: Zoning Board of Adjustment Meeting to be Conducted via ZOOM | `2022-01-08_news_14129.html` |
| 2022-02-02 | Sunshine Notice: Special Meeting for Zoning Board of Adjustment | `2022-02-02_news_14322.html` |
| 2022-02-22 | Sunshine Notice: Joint Meeting of the Planning Board, Zoning Board of Adjustment, Board of Education and the Board of Commissioners | `2022-02-22_news_14426.html` |
| 2022-07-08 | "Inside Nutley" Podcast - Episode 1 | `2022-07-08_news_15368.html` |
| 2022-11-29 | Sunshine Notice: Special Meeting of the Planning Board - Wednesday, December 14, 2022 | `2022-11-29_news_16245.html` |
| 2022-11-29 | Planning Board Notice of Hearing - Master Plan Reexamination Report - Wednesday, December 14, 2022 | `2022-11-29_news_16246.html` |
| 2023-01-24 | 2023 Nutley State of the Township Address | `2023-01-24_news_16532.html` |
| 2023-08-03 | Nutley Moving Forward with Ciccolini Project | `2023-08-03_news_17757.html` |
| 2024-04-23 | Commissioner Kelly Leads Nutley to Become the First Municipality in the Country to Enter Association of the United States Navy (AUSN) Municipal Government Partnership/Shared Services Pilot Program | `2024-04-23_news_19175.html` |
| 2025-01-03 | Nutley Disputes ON3 Developer's Claims, Vows to Fight Plans for Truck Depot | `2025-01-03_news_20574.html` |
| 2025-01-29 | Sunshine Notice: Joint Meeting of the Planning Board, Zoning Board of Adjustment, Board of Education and Board of Commissioners | `2025-01-29_news_20676.html` |
| 2025-03-06 | Nutley Appeals Court Order Supporting Developer's Plans for Kingland St. Truck Terminal | `2025-03-06_news_20893.html` |
| 2025-06-10 | Prism/ON3 Postpones Truck Depot Proposal, BOC Agrees to Settle Development and Legal Disputes | `2025-06-10_news_21305.html` |
| 2025-06-13 | 2025 Nutley State of the Township Address By Mayor John V. Kelly, III | `2025-06-13_news_21306.html` |
| 2025-06-18 | Prism/ON3 Developers Agree to Withdraw Truck Depot Proposal | `2025-06-18_news_21307.html` |
| 2026-06-11 | 2026 Nutley State of the Township Address by Mayor John V. Kelly, III | `2026-06-11_news_22824.html` |
| 2026-09-25 | Board of Commissioners FAQ on Potential Data Center | `2026-09-25_news_23273.html` |
| 2026-09-29 | Reckitt Plans New 145,000-Square-Foot R&D Facility at ON3 | `2026-09-29_news_23296.html` |


**Budget and taxes**: 36 posts.

| Published | Title (as posted) | File |
|---|---|---|
| 2015-12-03 | 2015 RAKES Program Helps Over 75 Senior Citizens | `2015-12-03_news_461.html` |
| 2020-12-03 | Open Letter from Mayor Tucci to Nutley Residents Regarding ON3 Redevelopment Project | `2020-12-03_news_10850.html` |
| 2021-10-14 | Employment Opportunity - Municipal Tax Collector's Office - F/T Position | `2021-10-14_news_13481.html` |
| 2021-10-20 | Employment Opportunity - Certified Municipal Finance Officer (CMFO) ** Updated: 10/27 | `2021-10-20_news_13522.html` |
| 2021-11-16 | ON3 Fiction vs. Fact | `2021-11-16_news_13763.html` |
| 2022-02-11 | Public Safety Always the Priority for the Nutley Police Department | `2022-02-11_news_14386.html` |
| 2022-03-21 | Sunshine Notice: Board of Commissioners 2022 Budget Workshop Meeting | `2022-03-21_news_14596.html` |
| 2022-07-13 | Important Property Tax Update | `2022-07-13_news_15388.html` |
| 2022-10-06 | Employment Opportunity - F/T Purchasing Clerk - Department of Revenue and Finance | `2022-10-06_news_15956.html` |
| 2022-12-22 | Nutley Residents Receive Preliminary Property Revaluation Letters | `2022-12-22_news_16385.html` |
| 2023-02-08 | ANCHOR Tax Relief Program Deadline February 28 | `2023-02-08_news_16618.html` |
| 2023-07-25 | 3rd Quarter Property Tax Bill Update | `2023-07-25_news_17673.html` |
| 2023-08-30 | Nutley Dept. of Revenue & Finance Shares Info on Discount Programs for Property Tax Relief | `2023-08-30_news_17888.html` |
| 2023-11-27 | Nutley RAKES Program Helps over 75 Senior Citizens | `2023-11-27_news_18384.html` |
| 2024-03-01 | Commissioner Evans Urges Residents to Take Advantage of Senior Freeze Property Tax Reimbursement | `2024-03-01_news_18968.html` |
| 2024-04-11 | Mayor Scarpelli Sets Residential Shredding Day This Saturday | `2024-04-11_news_19100.html` |
| 2024-05-08 | Township of Nutley Board of Commissioners Follow Up Statement on School District Financial Issues | `2024-05-08_news_19284.html` |
| 2024-05-09 | 2024 Budget Workshop Meeting Sunshine Notice | `2024-05-09_news_19276.html` |
| 2024-05-12 | Commissioners Kelly and Evans Welcome Second Annual One Day Lemonade Stand Workshop to Inspire Young Entrepreneurs | `2024-05-12_news_19328.html` |
| 2024-07-26 | 2024 Third Quarter Property Tax Bill Update | `2024-07-26_news_19664.html` |
| 2024-08-16 | Commissioner Evans Issues Anchor Property Tax Relief Program Update | `2024-08-16_news_19814.html` |
| 2024-09-03 | ANCHOR & Senior Freeze Programs Seminar - September 10, 2024 | `2024-09-03_news_19884.html` |
| 2025-01-09 | Nutley Board of Commissioners Act to Save State Tax Aid and Invest in Our Children | `2025-01-09_news_20572.html` |
| 2025-02-14 | New Jersey Combined Property Tax Relief for Seniors Program Update | `2025-02-14_news_20891.html` |
| 2025-02-24 | Sunshine Notice: Board of Commissioners 2025 Budget Workshop Meeting | `2025-02-24_news_20778.html` |
| 2025-05-14 | Commissioner Evans Introduces Nutley Township Municipal Budget at BOC Meeting | `2025-05-14_news_21198.html` |
| 2025-07-16 | Commissioner Evans Announces Property Tax Bill Update | `2025-07-16_news_21430.html` |
| 2025-07-25 | Nutley BOC Adopts 2025 Budget | `2025-07-25_news_21457.html` |
| 2026-02-11 | Commissioner Evans Issues Update on Stay NJ Property Tax Relief Program | `2026-02-11_news_22309.html` |
| 2026-05-08 | Township of Nutley Maintains Strong Financial Position While Managing Cost Increases in 2026 Budget | `2026-05-08_news_22772.html` |
| 2026-06-05 | Commissioner Tom Evans Advises Residents: NJ Mortgage Assistance Portal Closing Soon | `2026-06-05_news_22798.html` |
| 2026-07-27 | Commissioner Evans Announces Property Tax Bill Update | `2026-07-27_news_23015.html` |
| 2026-09-25 | Board of Commissioners FAQ on Potential Data Center | `2026-09-25_news_23273.html` |
| 2026-09-28 | Nutley Advances School Improvements Through One Nutley Initiative, Avoiding Costly Referendum | `2026-09-28_news_23287.html` |
| 2026-10-02 | Commissioner Evans Shares State Property Tax Relief Update | `2026-10-02_news_23421.html` |
| 2026-11-10 | Nutley Unveils Newly Renovated Commission Chambers at Town Hall | `2026-11-10_news_23494.html` |


### 6.15 The Mayor and a commissioner on the Planning Board

N.J.S.A. 40:55D-23 (UPDATED THROUGH P.L.2026, c.90, and J.R.2) sets the classes of Planning Board members:

> … Class I--the mayor or the mayor's designee in the absence of the mayor …

> … Class III--a member of the governing body to be appointed by it. …

> … The terms of the members composing Class II and Class III shall be for one year or terminate at the completion of their respective terms of office, whichever occurs first …

The Planning Board's calendar on the Township's meetings portal lists **222** meetings from 2016-01-06 to 2026-12-16 (33 cancelled; none listed in 2020). Its posted files are stored once each: **435** files, 2,145 pages (906 read by OCR): 186 minutes, 184 agenda, 62 attachment, 2 resolutions, 1 staff report. 27 plan sets and drawings are listed but not read. Only the Mayor's and the commissioner's lines are read from its minutes; the other members' votes are not listed in this section. These are Planning Board votes, never counted as Board of Commissioners votes.

**Appointments in the record.**

- The Board of Commissioners, Aug 5, 2008: "Commissioner Joseph P. Scarpelli, will be appointed to serve as a Class Ill member of the Planning Board of the Township of Nutley for a period of four (4) years through May 2012" (`2008-08-05_minutes_Minutes_6ed209.pdf` p.9). No later Board resolution naming a Class III member was found in the Board's online agendas, minutes or resolutions.

- The Planning Board's minutes, 2016-06-15: "Designation of Board Members by Mayor Scarpelli Commissioner Thomas Evans has been designated as a Class III member" (`2016-06-15_planning_board_Planning_Board_minutes_PB_Minutes_-_6-15-16_4b1fb4.pdf` p.1).

- The Planning Board's minutes, 2016-07-06: "Official Oath of Office and Oath of Allegiance was recited and executed by Commissioner Thomas Evans as a Planning Board Member/Class III" (`2016-07-06_planning_board_Planning_Board_minutes_PB_Minutes_-_7-6-16_09f53f.pdf` p.1).

- The Planning Board's minutes, 2018-01-17: "Commissioner Thomas J. Evans was sworn in as a Member of the Board, Class III" (`2018-01-17_planning_board_Planning_Board_minutes_PB_Minutes_-_1-17-18_3bc11f.pdf` p.1).

- The Planning Board's minutes, 2021-01-06: "Commissioner Joseph Scarpelli (officer) took their Oaths of Office with respect to the reorganization of the Board for 2021" (`2021-01-06_planning_board_Planning_Board_minutes_PB_Minutes_-_1-6-21_7e95a7.pdf` p.2).


**Who sat for the Board, by year** (the Planning Board's roll calls; minutes files per year in brackets):

| Year | Member | Seat on the roll call | Roll calls | Present | Excused or absent |
|---|---|---|---|---|---|
| 2016 [20] | Scarpelli | Mayor | 13 | 10 | 3 |
| 2016 [20] | Evans | Commissioner | 11 | 6 | 5 |
| 2016 [20] | Scarpelli | Commissioner | 7 | 5 | 2 |
| 2017 [3] | Scarpelli | Mayor | 3 | 1 | 2 |
| 2017 [3] | Evans | Commissioner | 3 | 0 | 3 |
| 2018 [23] | Scarpelli | Mayor | 23 | 21 | 2 |
| 2018 [23] | Evans | Commissioner | 23 | 11 | 12 |
| 2019 [20] | Scarpelli | Mayor | 20 | 17 | 3 |
| 2019 [20] | Evans | Commissioner | 20 | 8 | 12 |
| 2021 [19] | Tucci | Mayor | 19 | 14 | 5 |
| 2021 [19] | Scarpelli | Commissioner | 19 | 17 | 2 |
| 2022 [20] | Scarpelli | Mayor | 12 | 11 | 1 |
| 2022 [20] | Tucci | Mayor | 8 | 5 | 3 |
| 2022 [20] | Scarpelli | Commissioner | 8 | 8 | 0 |
| 2022 [20] | Tucci | Commissioner | 12 | 7 | 5 |
| 2023 [19] | Scarpelli | Mayor | 19 | 18 | 1 |
| 2023 [19] | Tucci | Commissioner | 19 | 10 | 9 |
| 2024 [18] | Kelly | Mayor | 9 | 7 | 2 |
| 2024 [18] | Scarpelli | Mayor | 8 | 6 | 2 |
| 2024 [18] | Scarpelli | Commissioner | 10 | 7 | 3 |
| 2024 [18] | Tucci | Commissioner | 8 | 6 | 2 |
| 2025 [25] | Kelly | Mayor | 23 | 10 | 13 |
| 2025 [25] | Scarpelli | Commissioner | 24 | 23 | 1 |
| 2026 [19] | Kelly | Mayor | 16 | 10 | 6 |
| 2026 [19] | Scarpelli | Commissioner | 18 | 15 | 3 |


Every "Mayor" on these roll calls is the member the Board's own records show as Mayor on that date: 240 of 240 lines agree.


**Their votes recorded by name.** Many Planning Board minutes give a vote only as "unanimously passed"; the table counts the votes the minutes list member by member.

| Member | Seat | Yes | No | Abstained | Listed but not voting | First | Last |
|---|---|---|---|---|---|---|---|
| Evans | Commissioner | 10 | 0 | 1 | 0 | 2018-01-17 | 2019-11-20 |
| Scarpelli | Mayor | 39 | 1 | 1 | 0 | 2018-01-17 | 2024-01-03 |
| Scarpelli | Commissioner | 44 | 1 | 0 | 0 | 2021-01-06 | 2026-10-07 |
| Tucci | Mayor | 15 | 0 | 0 | 0 | 2021-01-06 | 2022-05-04 |
| Tucci | Commissioner | 20 | 0 | 0 | 0 | 2022-05-18 | 2024-05-01 |
| Kelly | Mayor | 8 | 1 | 0 | 2 | 2024-08-07 | 2026-07-01 |


Votes on which the Mayor or the commissioner did not vote yes:

| Date | Member | Seat | Answer | Item (heading in the minutes) | All members' answers | Source |
|---|---|---|---|---|---|---|
| 2019-01-09 | Evans | Commissioner | ABSTAIN | 293Prospect Street Subdivision | YES 7, ABSTAIN 3, ABSENT 2 | `2019-01-09_planning_board_Planning_Board_minutes_PB_Minutes_-_1-9-19_1b101c.pdf` p.2 |
| 2019-01-09 | Scarpelli | Mayor | ABSTAIN | 293Prospect Street Subdivision | YES 7, ABSTAIN 3, ABSENT 2 | `2019-01-09_planning_board_Planning_Board_minutes_PB_Minutes_-_1-9-19_1b101c.pdf` p.2 |
| 2022-10-19 | Scarpelli | Mayor | NO | 443 Harrison Street | YES 4, NO 4 | `2022-10-19_planning_board_Planning_Board_minutes_PB_Minutes_-_10-19-22_0952a0.pdf` p.8 |
| 2024-08-07 | Kelly | Mayor | NO | Site Plan Approval - 382 Franklin Avenue | YES 8, NO 1 | `2024-08-07_planning_board_Planning_Board_minutes_PB_Minutes_-_8-7-24_c7662a.pdf` p.4 |
| 2025-05-21 | Scarpelli | Commissioner | NO | 85 Grant Avenue | YES 8, EXCUSED 3, NO 1 | `2025-05-21_planning_board_Planning_Board_minutes_PB_Minutes_-_5-21-25_db789d.pdf` p.2 |
| 2025-08-27 | Kelly | Mayor | EXCUSED | 777-789 Bloomfield Avenue | YES 8, PRESENT 1, EXCUSED 1 | `2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.3 |
| 2025-08-27 | Kelly | Mayor | EXCUSED | Pre-Prepared Resolution | YES 9, EXCUSED 1 | `2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.3 |


On 2019-01-09 the minutes introduce that roll call with "Upon a vote of the Board there was an unanimous approval of the subdivisionapplication" (`2019-01-09_planning_board_Planning_Board_minutes_PB_Minutes_-_1-9-19_1b101c.pdf` p.2), while the roll call itself lists abstentions and absences.


**The Mayor and the Mayor's designee on the same vote.** On 4 votes the minutes list the Mayor and the member that meeting's roll call names as the "Mayor's Designee" as both voting. N.J.S.A. 40:55D-23 describes Class I as "the mayor or the mayor's designee in the absence of the mayor". The minutes do not say which seat each held on those votes.

| Date | Mayor's answer | Item (heading in the minutes) | All members' answers | Source |
|---|---|---|---|---|
| 2025-04-02 | YES | (no heading) | YES 10 | `2025-04-02_planning_board_Planning_Board_minutes_PB_Minutes_4-2-25_c95a10.pdf` p.4 |
| 2025-06-18 | YES | Redevelopment Plans Consistency Review Presentation | YES 9 | `2025-06-18_planning_board_Planning_Board_minutes_PB_Minutes_-_6-18-25_0cbf82.pdf` p.3 |
| 2025-06-18 | YES | (no heading) | YES 9 | `2025-06-18_planning_board_Planning_Board_minutes_PB_Minutes_-_6-18-25_0cbf82.pdf` p.4 |
| 2026-03-04 | YES | Ordinance No. 2608 (the motion reads Ordinance 3608) | YES 9 | `2026-03-04_planning_board_Planning_Board_minutes_PB_Minutes_-_3-4-26_3a0cd6.pdf` p.4 |


**Redevelopment: the two boards in sequence.** N.J.S.A. 40A:12A-6 requires the governing body, by resolution, to authorize the Planning Board's preliminary investigation of an area; the Planning Board holds the hearing and recommends; the governing body decides. The Mayor and the commissioner vote at both stages. The Board's referrals on its agendas, with its own recorded votes:

| Date | Measure | Agenda text | Board vote | Source |
|---|---|---|---|---|
| 2014-03-18 | RES 67-14 | Authorize the Planning Board to conduct a Preliminary Investigation of Certain Properties within the Township for Potential Redevelopment | AYE 5 | `2014-03-18_agenda_Agenda_9fd5e4.pdf` p.2 |
| 2019-03-19 | RES 83-19 | Resolution of the Board of Commissioners authorizing the Planning Board of the Township of Nutley to conduct a preliminary investigation of certain p… | AYE 5 | `2019-03-19_agenda_Agenda_37d8ee.pdf` p.3 |
| 2020-10-06 | RES 221-20 | A Resolution of the Board of Commissioners authorizing the Planning Board of the Township of Nutley to conduct a Preliminary Investigation of certain… | AYE 5 | `2020-10-06_agenda_Agenda_9e0493.pdf` p.4 |
| 2020-10-06 | RES 222-20 | A Resolution of the Board of Commissioners authorizing the Planning Board of the Township of Nutley to conduct a Preliminary Investigation of certain… | AYE 5 | `2020-10-06_agenda_Agenda_9e0493.pdf` p.4 |
| 2020-10-06 | RES 223-20 | A Resolution of the Board of Commissioners of the Township of Nutley directing the Township Clerk to refer and submit a form of resolution to the Tow… | AYE 5 | `2020-10-06_agenda_Agenda_9e0493.pdf` p.4 |
| 2021-04-06 | RES 83-21 | A Resolution of the Board of Commissioners authorizing and directing the Planning Board of the Township of Nutley to conduct a preliminary investigat… | AYE 5 | `2021-04-06_agenda_BOC_Agenda_-_4-6-21_39f694.pdf` p.5 |
| 2023-09-19 | RES 217-23 | Resolution of the Board of Commissioners authorizing the Planning Board of the Township of Nutley to conduct a preliminary investigation of certain p… | AYE 5 | `2023-09-19_agenda_BOC_Agenda_-_9-19-23_44d448.pdf` p.3 |
| 2025-10-07 | RES 272-25 | Resolution of the Board of Commissioners authorizing the Planning Board of the Township of Nutley to conduct a preliminary investigation of certain p… | AYE 5 | `2025-10-07_agenda_BOC_Agenda_-_10-7-25_d42c81.pdf` p.5 |
| 2025-11-05 | RES 303-25 | Authorizing the Planning Board of the Township of Nutley to conduct a preliminary investigation of certain property within the Township for potential… | AYE 4, ABSENT 1 | `2025-11-05_agenda_BOC_Agenda_-_11-5-25_3f3d1c.pdf` p.3 |


The Planning Board's recorded votes on redevelopment matters (investigations, need determinations, plan consistency reviews):

| Date | The Board's members' answers | Motion (from the minutes) | Source |
|---|---|---|---|
| 2018-08-01 | Evans (Commissioner) Yes; Scarpelli (Mayor) Yes | Mr. Arcuti also made a motion to approve the Nutley Phase IIA Redevelopment Plan with no changes or recommendations, seconded by Mayor Scarpelli. Board Roll Call | `2018-08-01_planning_board_Planning_Board_minutes_PB_Minutes_-_8-1-18_2d47e6.pdf` p.5 |
| 2021-02-24 | Scarpelli (Commissioner) Yes; Tucci (Mayor) Yes | Mayor Tucci made a motion to approve the Resolution. | `2021-02-24_planning_board_Planning_Board_minutes_PB_Minutes_-_2-24-21_4cbd37.pdf` p.2 |
| 2021-03-24 | Scarpelli (Commissioner) Yes; Tucci (Mayor) Yes | In addition as stated on page 1 of the report, first paragraph, the purpose of the DMR report was to evaluate these properties as an \\| area in need of redevelopment with condemnation which Mr. Del Tu… | `2021-03-24_planning_board_Planning_Board_minutes_PB_Minutes_-_3-24-21_1b0c7a.pdf` p.8 |
| 2022-08-03 | Scarpelli (Mayor) Yes | A motion was passed to approve the application with recommendation to increase the number of bicycle parking spaces and the removing proposed childcare facilities: | `2022-08-03_planning_board_Planning_Board_minutes_PB_Minutes_-_8-3-22_b3574f.pdf` p.5 |
| 2022-10-05 | Scarpelli (Mayor) Yes; Tucci (Commissioner) Yes | A motion was passed to accept the Redevelopment Plan as being consistent with the Master Plan, with the following changes: recommendation to remove the public school use and recommendation to increas… | `2022-10-05_planning_board_Planning_Board_minutes_PB_Minutes_-_10-5-22_db7790.pdf` p.5 |
| 2022-10-19 | Scarpelli (Mayor) Yes; Tucci (Commissioner) Yes | An Invoice for Lisa Zitola for $150.00 for her attendance at the September 7" meeting was approved by the Board. \\| Memorialization of Resolution: \\| Ciccolini Franklin Avenue Redevelopment Plan Lots 2… | `2022-10-19_planning_board_Planning_Board_minutes_PB_Minutes_-_10-19-22_0952a0.pdf` p.2 |
| 2023-11-01 | Scarpelli (Mayor) Yes; Tucci (Commissioner) Yes | A motion was made and unanimously passed to designate the properties in need of redevelopment in connection with N.J.S.A. 40A:12A-5 (d) and/or N.J.S.A. 40A:12A-3. | `2023-11-01_planning_board_Planning_Board_minutes_PB_Minutes_-_11-1-23_0fa1e1.pdf` p.3 |
| 2024-05-01 | Tucci (Commissioner) Yes | A motion was made and unanimously passed to accept the Amendment to the Housing Element and Fair Share Plan with the addition of the proposed language: | `2024-05-01_planning_board_Planning_Board_minutes_PB_Minutes_-_5-1-24_923f63.pdf` p.3 |
| 2025-06-18 | Kelly (Mayor) Yes; Scarpelli (Commissioner) Yes | A motion was made and passed to accept that the Roche Southside Kingsland Street Redevelopment Plan (Block 2000, Lots 1, 4, 5 and Block 2101, Lot 1) is deemed consistent with the Town's Master Plan. | `2025-06-18_planning_board_Planning_Board_minutes_PB_Minutes_-_6-18-25_0cbf82.pdf` p.3 |
| 2025-06-18 | Kelly (Mayor) Yes; Scarpelli (Commissioner) Yes | A motion was made and passed to accept that the Roche Innovation Center Redevelopment Plan (Block 101, Lot 2, Block 200, Lots 1, 2, 3, 4, 5, 6, and 24, as well as Windsor Place right-of-way) is deeme… | `2025-06-18_planning_board_Planning_Board_minutes_PB_Minutes_-_6-18-25_0cbf82.pdf` p.4 |
| 2025-11-06 | Scarpelli (Commissioner) Yes | A motion was made to approve the Innovation Center application subject to the conditions discussed at the October 29, 2025 meeting, and consistent with the draft resolution prepared: | `2025-11-06_planning_board_Planning_Board_minutes_PB_Minutes_-_11-6-25_746e46.pdf` p.3 |
| 2025-11-12 | Scarpelli (Commissioner) Yes | A motion was made to approve the Franklin Avenue project of Block 3100, Lots 28, 29, 30, 32, 33, 34, 35, and 37, including 537 Franklin Avenue and 517, 521, and 525 Franklin Avenue, with deviations a… | `2025-11-12_planning_board_Planning_Board_minutes_PB_Minutes_-_11-12-25_06e1db.pdf` p.4 |
| 2025-12-03 | Scarpelli (Commissioner) Yes | A motion u,as made to memorialize the Franklin Avenue RedevelopmenURehabilitation Area Application, with deviations and conditions as set forth on the record: | `2025-12-03_planning_board_Planning_Board_minutes_PB_Minutes_-_12-3-25_6d003a.pdf` p.2 |
| 2026-02-04 | Scarpelli (Commissioner) Yes | A motion was made and passed that the property (Lot 9, Block 102 known as 300 Kingsland Street) be designated as an area in need of redevelopment, non-condemnation and is consistent with the Master P… | `2026-02-04_planning_board_Planning_Board_minutes_PB_Minutes_-_2-4-26_24a5da.pdf` p.3 |
| 2026-07-01 | Kelly (Mayor) Yes; Scarpelli (Commissioner) Yes | A motion was nrade and passed that the Roche Town Home Redevelopment Plan for Block 102. Lot 9 is determined to be consistent with the Tou,nship's Master Plan and recommended that the Commissioners a… | `2026-07-01_planning_board_Planning_Board_minutes_PB_Minutes_-_7-1-26_09fdb2.pdf` p.3 |


**777-789 Bloomfield Avenue (special meeting, Aug 27, 2025).** The Planning Board heard the owners' subdivision and variance application: "All came to a unanimous decision to dissolve the condominium association so the property could legally be sold to the township" (`2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.2). On the vote, Commissioner Scarpelli: yes; Mayor Kelly: excused (`2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.3). Afterwards: "Commissioner Scarpelli, on behalf of the Nutley Board of Commissioners, expressed their deep appreciation to all sitting board members for their time and efforts over the summer to address and complete the process in a timely and professional manner" (`2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.3). The minutes state no relationship between the owners and a Board member; what Commissioner Tucci said about one is quoted in section 2.1 of [who_sells_to_whom.md](who_sells_to_whom.md), with the four owners' names from the application. The Board's bill lists show 10 payments to 777 NUTLEY, LLC totalling $5,336,116.00 (2025-05-06 to 2026-12-01; section 6.6).


Every line above is in `reports/planning_board_member_records.csv` (names other than the Mayor's and commissioners' removed).


### 6.16 The Township's other boards

The law keeps elected officials off the zoning board, has the Mayor appoint the historic preservation and shade tree commissions, and makes the Mayor a member of the library board:

- N.J.S.A. 40:55D-69 (zoning board of adjustment; UPDATED THROUGH P.L.2026, c.90, and J.R.2): "No member may hold any elective office or position under the municipality."
- N.J.S.A. 40:55D-107 (historic preservation commission; UPDATED THROUGH P.L.2026, c.90, and J.R.2): "The mayor or, if so specified by ordinance, the chairman of the planning board shall appoint all members of the commission"
- N.J.S.A. 40:64-1 (shade tree commission; UPDATED THROUGH P.L.2026, c.90, and J.R.2): "The members and alternate members shall be appointed by the mayor or other chief executive officer of the municipality"
- N.J.S.A. 40:54-9 (library board of trustees (the Mayor is a member); UPDATED THROUGH P.L.2026, c.90, and J.R.2): "one of whom shall be the mayor or other chief executive officer of the municipality"

What the Township's meetings portal lists for each board, and what is stored (each file once; residents' and businesses' property applications are listed but not fetched: they are private papers and say nothing of the Board):

| Board | Years listed | Meetings | Cancelled | Files listed | Files stored | Pages | Applications not fetched |
|---|---|---|---|---|---|---|---|
| Zoning Board of Adjustment | 2016-2026 | 139 | 1 | 645 | 264 | 1,065 (372 OCR) | 379 |
| Historic Preservation Commission | 2021-2026 | 72 | 10 | 95 | 88 | 191 (10 OCR) | 7 |
| Rent Leveling Board | 2021-2026 | 57 | 2 | 50 | 50 | 54 (0 OCR) | 0 |
| Library Board of Trustees | 2021-2026 | 45 | 0 | 0 | 0 | 0 (0 OCR) | 0 |
| Shade Tree Commission | 2021-2026 | 32 | 0 | 5 | 5 | 6 (3 OCR) | 0 |


The Library Board of Trustees' 45 listed meetings carry no files on the portal, so the Mayor's seat there (N.J.S.A. 40:54-9) cannot be read from the Township's records.


**Where the Board and its members appear in these records.** 42 sentences name the Board of Commissioners, or a commissioner or the Mayor by title (Historic Preservation Commission: 38, Shade Tree Commission: 2, Rent Leveling Board: 2). A surname without a title is not counted, because these boards' members and the residents before them share some of the members' surnames. The Zoning Board of Adjustment's 119 minutes files (727 pages) name neither the Board nor any of its members.

| Date | Board | Named (title as printed) | What the record says | Source |
|---|---|---|---|---|
| 2021-01-12 | Shade Tree Commission | Tucci (Mayor) | ' -- Old Business: Michelle Alberti highlighted the December Monthly Shade Tree Reports. _ Greg Palma went over key points in the letter he had written to Mayor Tucci. . | `2021-01-12_other_board_Shade_Tree_Commission_minutes_STC_Minutes_-_1-12-21_89e8a8.pdf` p.1 |
| 2021-01-21 | Historic Preservation Commission | Tucci (Mayor) | For the four (4) abovementioned properties, once all the applications are complete, Mr. Simko will coordinate signing by Mayor Tucci. | `2021-01-21_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_1-21-21_bb9039.pdf` p.3 |
| 2021-02-18 | Historic Preservation Commission | Tucci (Mayor) | For items (b) through (e), applications will be presented to Mayor Tucci for signatures during the week of February 22, 2021. | `2021-02-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_2-18-21_631285.pdf` p.2 |
| 2021-02-18 | Historic Preservation Commission | Tucci (Mayor); Kelly (Commissioner) | It was brought to the attention of the Committee that planning for some sort of QR-code based historical marker system is being developed by Mayor Tucci and Commissioner Kelly. | `2021-02-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_2-18-21_631285.pdf` p.2 |
| 2021-03-18 | Historic Preservation Commission | Kelly (Commissioner) | Mr. Intindola reports that Commissioner Kelly responded regarding the proposed landmark project as reported by a member of the public. | `2021-03-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_3-18-21_19b951.pdf` p.1 |
| 2021-03-18 | Historic Preservation Commission | Tucci (Mayor) | Mr. Levendusky reports that Mayor Tucci was provided notice of this meeting per ordinance in his capacity of properties' owner, informing him of the committee's review of the applications. | `2021-03-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_3-18-21_19b951.pdf` p.2 |
| 2021-06-17 | Historic Preservation Commission | Evans (Commissioner) | Budget - Mr. Michels will prepare and present a budget to Comm. Evans | `2021-06-17_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_6-17-21_040b3b.pdf` p.2 |
| 2021-09-16 | Historic Preservation Commission | Evans (Commissioner) | Communications and bills Commissioner Evans stated that due to Hurricane Ida, our budget request cannot be considered until November. | `2021-09-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_9-16-21_9a351a.pdf` p.1 |
| 2021-10-21 | Historic Preservation Commission | Scarpelli (Commissioner) | There is concern from residents that the Township will build a sidewalk per a letter to residents from Commissioner Scarpelli dated August 3, 2021. | `2021-10-21_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_10-21-21_90d0f7.pdf` p.2 |
| 2021-11-18 | Historic Preservation Commission | Scarpelli (Commissioner) | Mr. Levendusky is still working on the letter to Commissioner Scarpelli. | `2021-11-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_11-18-21_58622c.pdf` p.2 |
| 2021-11-18 | Historic Preservation Commission | Tucci (Mayor) | Mr. Simko is waiting on a response from Mayor Tucci and Superintendent Glazer regarding the school murals and the UN monument in Kingsland Park. | `2021-11-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_11-18-21_58622c.pdf` p.2 |
| 2021-12-16 | Historic Preservation Commission | Scarpelli (Commissioner) | Mr. Levendusky spoke to Comm. Scarpelli about the roadwork. | `2021-12-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_12-16-21_1d5246.pdf` p.2 |
| 2021-12-16 | Historic Preservation Commission | Scarpelli (Commissioner) | Comm. Scarpelli is fine with any suggestions. | `2021-12-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_12-16-21_1d5246.pdf` p.2 |
| 2021-12-16 | Historic Preservation Commission | Tucci (Mayor) | Mayor Tucci has given the green light to landmark the UN Monument, but not the garden. | `2021-12-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_12-16-21_1d5246.pdf` p.2 |
| 2022-01-20 | Historic Preservation Commission | Scarpelli (Commissioner) | Mr. Levendusky communicated with Commissioner Scarpelli about our goals i.e. markers, the Township website, a budget, etc. | `2022-01-20_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_1-20-22_87f84e.pdf` p.1 |
| 2022-02-17 | Historic Preservation Commission | Tucci (Mayor) | Mr. Simko will send to Mayor Tucci for approval, the Committee was satisfied as to its completeness. | `2022-02-17_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_2-17-22_e587e1.pdf` p.2 |
| 2022-04-21 | Historic Preservation Commission | Tucci (Mayor) | UN Garden (Kingsland Park) - John Simko - application is submitted and signed by Mayor Tucci. | `2022-04-21_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_4-21-22_c226ab.pdf` p.1 |
| 2022-12-15 | Historic Preservation Commission | the Board (Board of Commissioners) | It was suggested that we approach the Board of Commissioners for a budget again in the near future. | `2022-12-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_12-15-22_de6eab.pdf` p.2 |
| 2023-04-20 | Historic Preservation Commission | the Board (Board of Commissioners) | The hope is that the critical issues can be brought to the Board of Commissioners' attention. | `2023-04-20_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_4-20-23_f1b05e.pdf` p.2 |
| 2023-06-15 | Historic Preservation Commission | Tucci (Commissioner) | NHPC web pages - Jim Levendusky to reach out to Commissioner Tucci about adding web pages for the NHPC. | `2023-06-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_6-15-23_2e141b.pdf` p.2 |
| 2023-07-20 | Historic Preservation Commission | Tucci (Commissioner) | NHPC Page on Township Site - Comm. Tucci agreed with adding additional content during a discussion after the aforementioned July 5 Planning Board Meeting. | `2023-07-20_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_7-20-23_359be6.pdf` p.2 |
| 2024-02-15 | Historic Preservation Commission | Tucci (Commissioner) | John Simko will approach Commissioner Tucci regarding a marker for Town Hall | `2024-02-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_2-15-24_c2a530.pdf` p.2 |
| 2024-08-15 | Historic Preservation Commission | Kelly (Mayor) | …Mr. Levendusky was re-appointed by Mayor Kelly and sworn in on the day of this meeting, August 15, 2024. | `2024-08-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_8-15-24_3f5e33.pdf` p.1 |
| 2024-08-15 | Historic Preservation Commission | Kelly (Mayor) | Communications and bills Mr. Intindola sent the recommended revisions to the Ordinance from NJHT to Mayor Kelly. | `2024-08-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_8-15-24_3f5e33.pdf` p.1 |
| 2024-09-19 | Historic Preservation Commission | Tucci (Commissioner) | Levendusky also advised that he emailed Commissioner Tucci inquiring about an historical marker for Town Hall. | `2024-09-19_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_9-19-24_ef51df.pdf` p.1 |
| 2024-11-21 | Historic Preservation Commission | Tucci (Commissioner) | Mr. Levendusky has been in contact with Commissioner Tucci about installing a historic marker at Town Hall. | `2024-11-21_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_11-21-24_0ae307.pdf` p.1 |
| 2025-01-16 | Historic Preservation Commission | the Board (Commissioners) | Mr. Levendusky suggested we write a letter to the Commissioners. | `2025-01-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_1-16-25_da54e6.pdf` p.2 |
| 2025-01-16 | Historic Preservation Commission | Kelly (Mayor) | Mr. Intindola contacted Mayor Kelly and Township Attorney Bruno w/ ordinance suggestions that were given by NJSHPO, and invited them to a future meeting. | `2025-01-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_1-16-25_da54e6.pdf` p.2 |
| 2025-01-16 | Historic Preservation Commission | Tucci (Commissioner) | Mr. Levendusky had not heard from Commissioner Tucci about the content of the sign. | `2025-01-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_1-16-25_da54e6.pdf` p.2 |
| 2025-02-20 | Historic Preservation Commission | the Board (Commissioners) | Commissioners have accepted the verbiage, design, and configuration (one- sided, 16" x 24", mounted on the building). | `2025-02-20_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_2-20-25_748b8b.pdf` p.1 |
| 2025-03-13 | Rent Leveling Board | the Board (Commissioners) | Mr. Salvador Scarpelli reported that the Commissioners are looking to amend the sewage code but did not know any of the details. | `2025-03-13_other_board_Rent_Leveling_Board_minutes_RLB_Minutes_-_3-13-25_960eca.pdf` p.1 |
| 2025-03-20 | Historic Preservation Commission | Tucci (Commissioner) | Mr. Levendusky is waiting for a response from Commissioner Tucci regarding placement of the marker. | `2025-03-20_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_3-20-25_9bc701.pdf` p.1 |
| 2025-04-10 | Rent Leveling Board | the Board (Commissioners) | The Board deferred discussion on the matter of sewage use being billed to the landlord at the commercial rate until after the Commissioners pass an Ordinance modifying the current billing process | `2025-04-10_other_board_Rent_Leveling_Board_minutes_RLB_Minutes_-_4-10-25_0a477e.pdf` p.2 |
| 2025-05-15 | Historic Preservation Commission | Petracco (Commissioners); Tucci (Commissioners) | Mr. Levendusky sent an email to Commissioners Petracco and Tucci to set up an in-person meeting to further discuss the driveway issue. | `2025-05-15_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_5-15-25_b67d02.pdf` p.2 |
| 2025-08-21 | Historic Preservation Commission | Kelly (Mayor); Tucci (Commissioner) | Approved by Mayor Kelly and Commissioner Tucci | `2025-08-21_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_8-21-25_f39bcd.pdf` p.1 |
| 2026-01-15 | Historic Preservation Commission | Tucci (Commissioner) | Mr. Levendusky will speak with Commissioner Tucci about getting an architectural evaluation | `2026-01-15_other_board_Historic_Preservation_Commission_minutes_HPC_Meeting_Minutes_-_1-15-26_8b56a5.pdf` p.2 |
| 2026-02-19 | Historic Preservation Commission | Tucci (Commissioner) | Mr. Levendusky met with Frank DeMaio and Commissioner Tucci on Friday 2/15. | `2026-02-19_other_board_Historic_Preservation_Commission_minutes_HPC_Meeting_Minutes_-_2-19-26_6c1dfb.pdf` p.1 |
| 2026-04-28 | Shade Tree Commission | Tucci (Commissioner) | Township of Nutley Commissioner Mauro G. Tucci Department of Parks and Recreation 44 Park Avenue Nutley, NJ 07110 Shade Tree Committee Meeting Tuesday, June 9th, 2026 AGENDA Monthly Shade Tree Reports: | `2026-04-28_other_board_Shade_Tree_Commission_agenda_Shade_Tree_Agenda_-_6-9-26_3c4873.pdf` p.1 |
| 2026-08-20 | Historic Preservation Commission | the Board (Board of Commissioners) | Request a proclamation from state representation and a corresponding one from the Board of Commissioners time to the March 5, 2027 anniversary date. | `2026-08-20_other_board_Historic_Preservation_Commission_minutes_HPC_Meeting_Minutes_-_8-20-26_70789c.pdf` p.2 |


The "properties' owner" in the 2021-03-18 minutes is the Township: the same page lists "To recommend four township-owned properties be designated as historic landmarks" (`2021-03-18_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_3-18-21_19b951.pdf` p.2).


The Rent Leveling Board's minutes of 2025-03-13, 2025-04-10 refer to the Commissioners amending the sewer billing. The Board's own records for those months: Ordinance 3581, "AN ORDINANCE TO AMEND CHAPTER 585 OF THE CODE OF THE TOWNHISP OF NUTLEY, ENTITLED "SEWER" AND, MORE SPECIFICALLY, AMENDING ARTICLE VII" (`2025-05-06_ordinance_BOC_Ord_3581_-_Adopt_c69de0.pdf` p.1), on the Board's agendas 2025-03-18 (intro), 2025-04-01 (intro), 2025-05-06 (adopt); recorded votes 2025-04-01 introduction: 5 AYE; 2025-05-06 adoption: 5 AYE. The minutes do not name an ordinance; the two are set side by side, not matched.


Every sentence is in `reports/other_board_mentions.csv` (other people's names removed). The boards' own agendas, minutes and resolutions are searchable through the agent, labelled with the board's name.


### 6.17 What the Township's website says about its members, set beside the record

Each commissioner has a biography on the Township's website. These are the Township's own published descriptions of its officials, not Board records, and they give no dates for the roles they mention. They name organisations the members led or served. Below, each one is set beside the Board's measures that name the organisation, the member's recorded vote on each, and the bill-list payments made to it. Only measures from the member's time on the Board are counted. Because the biographies give no dates, the record cannot show whether a vote fell while the member held the role.

The Local Government Ethics Law says: "d. No local government officer or employee shall act in his official capacity in any matter where he, a member of his immediate family, or a business organization in which he has an interest, has a direct or indirect financial or personal involvement that might reasonably be expected to impair his objectivity or independence of judgment;" (N.J.S.A. 40A:9-22.5), and it defines interest this way: "d. "Interest" means the ownership or control of more than 10% of the profits, assets or stock of a business organization but shall not include the control of assets in a nonprofit entity or labor union;" (N.J.S.A. 40A:9-22.3). Whether any vote below involved a conflict is for the Local Finance Board to decide, not this report. The record shows only how each member voted.

| Member | Organisation | The biography says | Board measures naming it | The member's recorded votes on them | Bill-list payments to it |
|---|---|---|---|---|---|
| Tucci | Northwest Essex Community Healthcare Network | "" (`undated_township_page_commissioner-mauro-g-tucci.html` p.1) | 20 (2008–2026) | ABSTAIN 14, ABSENT 3, no vote online 2, AYE 1 | 8, $160,000.00 (2018–2025) |
| Tucci | Nutley Family Service Bureau | "In the past he has also served on the Nutley Shade Tree Commission and as co-chair of the Nutley Family Service Bureau Charity Ball." (`undated_township_page_commissioner-mauro-g-tucci.html` p.1) | 14 (2018–2026) | AYE 10, ABSENT 2, no vote online 2 | 37, $477,973.84 (2016–2026) |
| Tucci | Essex County Utilities Authority | "When he served as the Chair of the Essex County Utilities Authority, Mauro saved several million dollars for Essex County residents by renegotiating waste disp…" (`undated_township_page_commissioner-mauro-g-tucci.html` p.1) | 0 | - | 29, $2,159,688.23 (2016–2026) |
| Scarpelli | Nutley Family Service Bureau | "He has served on the Board of Directors of the Nutley Family Service Bureau, Scarpelli Civic Association and the Montclair/Glen Ridge/Nutley chapter of the Ame…" (`undated_township_page_commissioner-dr-joseph-p-scarpelli.html` p.1) | 14 (2018–2026), from the member's first meeting (2008-05-20) | AYE 12, no vote online 2 | 37, $477,973.84 (2016–2026) |
| Scarpelli | American Red Cross (Montclair/Glen Ridge/Nutley chapter) | "He has served on the Board of Directors of the Nutley Family Service Bureau, Scarpelli Civic Association and the Montclair/Glen Ridge/Nutley chapter of the Ame…" (`undated_township_page_commissioner-dr-joseph-p-scarpelli.html` p.1) | 5 (2009–2012), from the member's first meeting (2008-05-20) | AYE 5 | 1, $2,160.00 (2017–2017) |
| Scarpelli | Essex County College | "Continuing in this tradition, Dr. Scarpelli has served on the Essex County College Board of Trustees, the Nutley Board of Education, and the Essex County Board…" (`undated_township_page_commissioner-dr-joseph-p-scarpelli.html` p.1) | 0, from the member's first meeting (2008-05-20) | - | 8, $6,675.71 (2016–2022) |
| Kelly | Nutley Family Service Bureau | "John served on the board of Nutley Family Service Bureau, Nutley-Belleville Columbus Day Parade Committee, St. Patrick's Day Parade Committee, and John V. Kell…" (`undated_township_page_Mayor-John-V-Kelly-III.html` p.1) | 8 (2020–2026), from the member's first meeting (2020-05-19) | AYE 5, no vote online 2, ABSENT 1 | 37, $477,973.84 (2016–2026) |
| Kelly | Nutley-Belleville Columbus Day Parade Committee | "John served on the board of Nutley Family Service Bureau, Nutley-Belleville Columbus Day Parade Committee, St. Patrick's Day Parade Committee, and John V. Kell…" (`undated_township_page_Mayor-John-V-Kelly-III.html` p.1) | 63 (2021–2026), from the member's first meeting (2020-05-19) | AYE 63 | none in the lists |
| Kelly | St. Patrick's Day Parade Committee | "John served on the board of Nutley Family Service Bureau, Nutley-Belleville Columbus Day Parade Committee, St. Patrick's Day Parade Committee, and John V. Kell…" (`undated_township_page_Mayor-John-V-Kelly-III.html` p.1) | 20 (2022–2025), from the member's first meeting (2020-05-19) | AYE 16, no vote online 4 | none in the lists |
| Kelly | John V. Kelly Memorial Foundation | "John served on the board of Nutley Family Service Bureau, Nutley-Belleville Columbus Day Parade Committee, St. Patrick's Day Parade Committee, and John V. Kell…" (`undated_township_page_Mayor-John-V-Kelly-III.html` p.1) | 0, from the member's first meeting (2020-05-19) | - | none in the lists |
| Evans | Nutley Free Public Library | "He previously served as a member of the Board of Trustees for the Nutley Free Public Library and is a former advisory board member of the Center for Leadership…" (`undated_township_page_commissioner-thomas-j-evans.html` p.1) | 14 (2019–2023) | AYE 12, ABSENT 2 | 43, $17,657,549.06 (2016–2026) |


The Township's payments to the Nutley Free Public Library are set by law: "there shall annually be raised by taxation a sum equal to one-third of a mill" for the library (N.J.S.A. 40:54-8, a.), so they are not a choice the Board makes each year.


Each recorded abstention or NAY on those measures, with the member's own words where the minutes print them:

| Member | Organisation | Date | Measure | Vote | Words on the record | Source |
|---|---|---|---|---|---|---|
| Tucci | Northwest Essex Community Healthcare Network | 2012-02-21 | RES 57-12 | ABSTAIN | "I abstain." (`2012-02-21_minutes_Minutes_a0efdd.pdf` p.7) | `2012-02-21_minutes_Minutes_a0efdd.pdf` p.39 |
| Tucci | Northwest Essex Community Healthcare Network | 2012-12-18 | RES 329-12 | ABSTAIN | "I abstain." (`2012-12-18_minutes_Minutes_8fccfb.pdf` p.27) | `2012-12-18_minutes_Minutes_8fccfb.pdf` p.91 |
| Tucci | Northwest Essex Community Healthcare Network | 2013-12-17 | RES 301-13 | ABSTAIN | "I abstain." (`2013-12-17_minutes_Minutes_b60062.pdf` p.28) | `2013-12-17_minutes_Minutes_b60062.pdf` p.115 |
| Tucci | Northwest Essex Community Healthcare Network | 2014-12-02 | RES 302-14 | ABSTAIN | "I abstain." (`2014-12-02_minutes_Minutes_7f27d9.pdf` p.13) | `2014-12-02_minutes_Minutes_7f27d9.pdf` p.48 |
| Tucci | Northwest Essex Community Healthcare Network | 2015-12-15 | RES 370-15 | ABSTAIN | "I abstain." (`2015-12-15_minutes_Minutes_394e43.pdf` p.45) | `2015-12-15_minutes_Minutes_394e43.pdf` p.145 |
| Tucci | Northwest Essex Community Healthcare Network | 2016-11-21 | RES 279-16 | ABSTAIN | "Abstain." (`2016-11-21_minutes_Minutes_775a92.pdf` p.19) | `2016-11-21_resolution_Resolutions_fafba4.pdf` p.2 |
| Tucci | Northwest Essex Community Healthcare Network | 2017-07-05 | RES 149-17 | ABSTAIN | "Abstain." (`2017-07-05_minutes_Minutes_01b5b5.pdf` p.36) | `2017-07-05_resolution_Resolutions_10d3c3.pdf` p.2 |
| Tucci | Northwest Essex Community Healthcare Network | 2017-12-05 | RES 271-17 | ABSTAIN | "I abstain." (`2017-12-05_minutes_Minutes_b40fd2.pdf` p.17) | `2017-12-05_resolution_Resolutions_e26660.pdf` p.15 |
| Tucci | Northwest Essex Community Healthcare Network | 2018-12-04 | RES 289-18 | ABSTAIN | "I abstain." (`2018-12-04_minutes_Minutes_55f3d3.pdf` p.64) | `2018-12-04_resolution_Resolutions_9a7611.pdf` p.23 |
| Tucci | Northwest Essex Community Healthcare Network | 2019-11-07 | RES 257-19 | ABSTAIN | "Abstain." (`2019-11-07_minutes_Minutes_2c8e38.pdf` p.37) | `2019-11-07_resolution_Resolutions_535108.pdf` p.1 |
| Tucci | Northwest Essex Community Healthcare Network | 2020-12-01 | RES 290-20 | ABSTAIN | "Aye. Oh, I'm sorry. I abstain." (`2020-12-01_minutes_Minutes_9e328d.pdf` p.23) | `2020-12-01_resolution_Resolutions_7bc362.pdf` p.16 |
| Tucci | Northwest Essex Community Healthcare Network | 2021-11-04 | RES 295-21 | ABSTAIN | "I abstain." (`2021-11-04_minutes_BOC_Minutes_-_11-4-21_6864d8.pdf` p.27) | `2021-11-04_resolution_BOC_Resolutions_-_11-4-21_2c2d16.pdf` p.27 |
| Tucci | Northwest Essex Community Healthcare Network | 2023-10-17 | RES 239-23 | ABSTAIN | "I abstain." (`2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf` p.22) | `2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf` p.22 |
| Tucci | Northwest Essex Community Healthcare Network | 2024-11-21 | RES 336-24 | ABSTAIN |  | `2024-11-21_resolution_BOC_Resolutions_-_11-21-24_5e7d21.pdf` p.16 |


Every measure is in `reports/member_bio_organizations.csv`. Recorded votes of the Board's other members on the same measures are in the vote ledger.


### 6.18 Who sells to whom, and who owns the businesses

The full account is a report of its own, [who_sells_to_whom.md](who_sells_to_whom.md), with every deed, owner, payment total and vote cited. The section numbers below are that report's. Owners and officers are named only in the role a public record gives them.

1. **The largest purchase is 777 Bloomfield Avenue, $9,800,000.** The sellers were 777 Nutley, LLC and 413 Nutley, LLC. A Planning Board form lists four owners of 777 Nutley with 25% each: Robert Grogan, Gerard Tucci, Charles Gambino and John Canella. Gerard Tucci signed the deed. The two companies had paid Roche $1,800,000 in Dec 2023 for four of the building's six units and the corner lot. The Township's price includes a full renovation, which Commissioner Evans put at $7 million. Commissioner Tucci told the public that a brother belongs to the group that bought it (section 2.1).
2. **On Franklin Avenue the Township was buyer, then seller.** It paid 8 CB Realty, LLC (Robert V. Ciccolini) $3,425,000 in 2016. In Dec 2025 it sold that land and one more lot for $4,500,000 to a company of JMF Properties (section 2.2).
3. **The largest private sales are on the former Roche campus.** Roche sold it in 2016 for $88,445,068 to two companies behind the ON3 project, partly owned by Baupost funds, with Prism's Eugene Diaz as managing member. Since then Building 200 sold for $131,667,000 (Apr 15, 2022), Building 100 sold for $88,370,000 (Feb 5, 2020) and 111 Ideation Way sold for $36,750,000 (Oct 30, 2020) (section 4.2).
4. **Two investors were in two of these deals.** Robert Grogan and John Canella owned half of 777 Nutley. They also owned all of Diamond Spring, which sold the pool club at 116 Harrison Street for $6,150,000 in Aug 2024, while its tax exemption was before the Board (section 4.1).
5. **112 firms sold the Township $90,043,671.15 of goods and services** on the bill lists since 2016. The six largest: F. Basso Jr. Rubbish Removal, Inc. $13,946,443.01 (rubbish and recycling collection); Public Service Electric & Gas $6,374,529.83 (electricity and gas); National Fuel Oil, Inc. $3,517,628.22 (gasoline and diesel for Township vehicles, bought under a State contract); Delta Dental of New Jersey, Inc. $3,480,104.24 (employee dental insurance); Advanced Mechanical Corp. $3,244,277.38 (plumbing, heating, air conditioning and refrigeration); Inglesino firm $2,910,500.29 (legal counsel, mostly on redevelopment) (section 6).
6. **Who owns or runs the firm is on record for 29 of those 112, including 14 of the 15 paid the most.** No name could be confirmed for F. Basso Jr. The Township holds signed ownership statements from bidders but doesn't post them (section 11).
7. **The commissioners' own businesses:** no payment to Nutley Pool and Spa, Petracco and Sons Deli or PricewaterhouseCoopers is on the bill lists. The Township paid NECHN $170,000. Commissioner Tucci once ran that nonprofit, and abstained or was absent on each of its contracts since 2012 (section 8).


Appointments, recurring firms, members' votes on firms they had ties to, and the evidence for and against an "inner circle" are in [connections.md](connections.md).


## 7. What changed after the 2026-11-05 meeting

| Date | Meeting | Cancelled | Documents online | Votes in the ledger |
|---|---|---|---|---|
| 2026-11-05 | Board of Commissioners Meeting |  | agenda, bill_list, ordinance, proclamation, resolution | 0 |
| 2026-11-17 | Board of Commissioners Meeting - Cancelled | yes | none | 0 |
| 2026-11-23 | Board of Commissioners Special Meeting |  | ordinance | 0 |
| 2026-12-01 | Board of Commissioners Meeting |  | agenda, bill_list, ordinance, proclamation, report | 10 |
| 2026-12-03 | Board of Commissioners Special Meeting (via Zoom) |  | none | 0 |
| 2026-12-15 | Board of Commissioners Meeting |  | agenda | 15 |
| 2026-12-31 | Board of Commissioners Meeting |  | none | 0 |


### Documents posted for those meetings

| Meeting date | Type | File | Pages |
|---|---|---|---|
| 2026-11-05 | agenda | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` | 7 |
| 2026-11-05 | bill_list | `2026-11-05_bill_list_BOC_Bill_List_-_11-5-26_3e1a12.pdf` | 7 |
| 2026-11-05 | ordinance | `2026-11-05_ordinance_BOC_Ord_3627_-_Intro_3029ec.pdf` | 2 |
| 2026-11-05 | ordinance | `2026-11-05_ordinance_BOC_Ord_3628_-_Intro_b73a96.pdf` | 1 |
| 2026-11-05 | ordinance | `2026-11-05_ordinance_BOC_Ord_3629_-_Intro_6fd680.pdf` | 6 |
| 2026-11-05 | proclamation | `2026-11-05_proclamation_BOC_Proclamation_-_11-5-26_dbae19.pdf` | 1 |
| 2026-11-05 | resolution | `2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf` | 57 |
| 2026-11-23 | ordinance | `2026-11-23_ordinance_BOC_Ord_3630_-_Intro_376cb6.pdf` | 1 |
| 2026-11-23 | ordinance | `2026-11-23_ordinance_BOC_Ord_3631_-_Intro_ce35be.pdf` | 1 |
| 2026-12-01 | agenda | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` | 6 |
| 2026-12-01 | bill_list | `2026-12-01_bill_list_BOC_Bill_List_-_12-1-26_58ec8c.pdf` | 12 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3627_-_Adopt_e67a50.pdf` | 2 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3628_-_Adopt_19eb7d.pdf` | 1 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3629_-_Intro_157a66.pdf` | 8 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3632_-_Intro_5a8aab.pdf` | 2 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3633_-_Intro_7ff1fd.pdf` | 2 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3634_-_Intro_58affd.pdf` | 3 |
| 2026-12-01 | ordinance | `2026-12-01_ordinance_BOC_Ord_3635_-_Intro_438507.pdf` | 4 |
| 2026-12-01 | proclamation | `2026-12-01_proclamation_BOC_Proclamation_-_12-1-26_50e52e.pdf` | 1 |
| 2026-12-01 | report | `2026-12-01_report_Public_Safety_-_October_2026_9edbd1.pdf` | 4 |
| 2026-12-01 | report | `2026-12-01_report_Shade_Tree_-_October_2026_6ff312.pdf` | 8 |
| 2026-12-03 | ordinance | `2026-12-03_ordinance_BOC_Ord_3630_-_Adopt_1a6520.pdf` (repeats another file) | 1 |
| 2026-12-03 | ordinance | `2026-12-03_ordinance_BOC_Ord_3631_-_Adopt_ea3120.pdf` (repeats another file) | 1 |
| 2026-12-15 | agenda | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` | 6 |


### Agenda items listed for those meetings

| Meeting date | Item | Type | Agenda text | Source |
|---|---|---|---|---|
| 2026-11-05 | RES 292-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for Surplus Vehicles / 2019 Dodge Caravan & 2013 Ford Focus / Received by Tuesday, November 17, 2026 at 11:00… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 293-26 | resolution | Professional Services Contract Award / Hawkins, Delafield & Wood, LLP / Township Bond Counsel / January 1, 2027 through December 31, 2027 / Not to exceed: $17,500.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.2 |
| 2026-11-05 | RES 294-26 | resolution | Professional Services Contract Award / O'Toole Scrivo, LLC / Municipal Tax Counsel / January 1, 2027 through December 31, 2027 / Not to exceed: $42,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 295-26 | resolution | Professional Services Contract / Law Offices of Antonelli, Kantor and Rivera / Labor Counsel / December 1, 2026 through December 31, 2027 / Not to exceed: $75,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 296-26 | resolution | Professional Services Contract Award / NW Financial Group, LLC / Continuing Disclosure Services / January 1, 2027 through December 31, 2027/ Not to exceed: $2,500.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 297-26 | resolution | Professional Services Contract Award / Inglesino & Taylor, LLC / General Legal Issues / Open Public Records Act (OPRA) and Open Public Meetings Act (OPMA) / January 1, 2… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 298-26 | resolution | Professional Services Contract Award / Nisivoccia, LLP / Municipal Accountant / January 1, 2027 through December 31, 2027 / Not to exceed: $182,070.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 299-26 | resolution | Professional Services Contract Award / Hendricks Appraisal Company, LLC / Real estate appraiser / January 1, 2027 through December 31, 2027 / Not to exceed: $25,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 300-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for electrical services contract / Received by Tuesday, November 17, 2026 at 11:00 a.m. | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 301-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for plumbing service and purchase contract / Received by Tuesday, November 17, 2026 at 11:00 a.m. | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 302-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for recreation uniforms, equipment, and supplies contract / Received by Tuesday, November 17, 2026 at 11:00 a.… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 303-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for roofing service and purchase contract / Received by Tuesday, November 17, 2026 at 11:00 a.m. | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 304-26 | resolution | Contract Renewal / Tree Plus Inc. / Tree removal services / Not to exceed $40,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 305-26 | resolution | Contract Renewal / Advanced Mechanical Corp. / Heating, air condition, and refrigerator service and purchase / Not to exceed $120,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 306-26 | resolution | Professional Services Contract Award / O'Toole Scrivo, LLC / Outside Counsel for Employment Matters / January 1, 2027 through December 31, 2027 / Not to exceed: $25,000.… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 307-26 | resolution | Professional Services Contract Award / O'Toole Scrivo / Legal Counsel for ON3 Redevelopment Area / January 1, 2027 through December 31, 2027 / Not to exceed: $35,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 308-26 | resolution | Professional Services Contract Award / Inglesino & Taylor, LLC / Affordable Housing / January 1, 2027 through December 31, 2027 / Not to exceed: $15,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 309-26 | resolution | Professional Services Contract Award / NW Financial Group, LLC / Compliance and Procedural Matters Related to the Use of Township's Share of the American Rescue Plan / J… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 310-26 | resolution | Professional Services Contract Award / The Banker Group, LLC / Financial Impact Analyses and Various Redevelopment Projects / February 6, 2027 through December 31, 2027… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 311-26 | resolution | Contract Award / Union County Cooperative Pricing System / Purchase Goods and Services Approved by Co-op Vendor / January 1, 2027 through December 31, 2031 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 312-26 | resolution | Authorize the Township to purchase a block of support hours from Ocean Computer Group to be utilized on an as-needed basis / Not to exceed: $5,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 313-26 | resolution | Contract Renewal / CDW Government / Carbon Black antivirus software licensing / October 31, 2026 through October 30, 2027 / Not to exceed: $10,485.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 314-26 | resolution | Contract Renewal / CDW Government / VEEAM backup software for daily data backup / December 26, 2026 through December 25, 2027 / Not to exceed: $2,225.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 315-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for risk manager / Received by Tuesday, November 17, 2026 at 11:00 a.m. | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 316-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for accident and safety review consultant / Received by Tuesday, November 17, 2026 at 11:00 a.m. | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 317-26 | resolution | Professional Services Contract / Paul Ricci, AICP, P.P of Ricci Planning / Planning Expert for Zoning Ordinances / January 1, 2027 through December 31, 2027 / Not to exc… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 318-26 | resolution | 2027 Board of Commissioners Public Meeting Schedule | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 319-26 | resolution | 2027 Township of Nutley Holiday Schedule | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 320-26 | resolution | Refund recreation fees / Total: $355.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 321-26 | resolution | 2026 Budget Transfer/ Department of Parks and Public Property / Total: $35,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 322-26 | resolution | Execute a mutual release settlement with Murray Paving & Concrete, LLC for the Emergency Rescue Squad Interior Alterations Project / Total refund: $82,746.61 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 323-26 | resolution | Refund Johana Zegarra for a deck permit fee / 123 Prospect Street / Total: $138.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.3 |
| 2026-11-05 | RES 324-26 | resolution | Stephanie Afalla be granted 50% exemption / October 22, 2026 and all subsequent years / 120 Kenzel Avenue / Refund: $2,208.15 for 2026 property taxes | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 325-26 | resolution | Mauro Rutigliano be granted 100% exemption / October 20, 2026 and all subsequent years / 18 Margaret Avenue / Refund: $3,537.72 for 2026 property taxes | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 326-26 | resolution | Designating newspaper and electronic news source for the Township for 2027 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 327-26 | resolution | Rescind Resolution No. 309-25 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 328-26 | resolution | Authorize the execution of a Municipal Services Agreement with Arbor Hills / 432 Owners Inc. for solid waste collection and disposal for the year 2026 / Total: $18,144.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 329-26 | resolution | Contract Award / Badger Meter, Inc. / Operational, Reliability, and Functionality of the Township's Water Meter Reading and Billing System / Total: $88,059.20 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 330-26 | resolution | Contract Renewal / Edmunds Govtech, Inc. / Support and Maintenance of Proprietary Software for Township Financial, Utility, Billing, Tax Collection and Accounting Servic… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 331-26 | resolution | Authorize an Agreement with Northwest Essex Community Healthcare Network / Provision of Behavioral Healthcare Services to Nutley Residents / January 1, 2027 through Dece… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 332-26 | resolution | Authorize an Agreement with ARC of Essex County / Services for Mentally Disabled Individuals/ January 1, 2027 through December 31, 2027 / Total: $1,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 333-26 | resolution | Recognize November as National Diabetes Awareness Month | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 334-26 | resolution | Appoint John V. Kelly, III and Salvatore Ferraro as Representatives of the Community Development Block Grant Committee / January 1, 2027 through December 31, 2027 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 335-26 | resolution | Authorize an Agreement with the Board of Education / SLEO III School Security Officer for Good Shepard Academy | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 336-26 | resolution | Shared Services Agreement with the Borough of North Arlington / Police Pistol Range Facilities Use / January 1, 2027 through December 31, 2027 / Total: Not to exceed $2,… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 337-26 | resolution | Contract Renewal / Nutley Family Service Bureau / Food Bank and General Services for Nutley Residents / January 1, 2027 through December 31, 2027 / Not to exceed: $65,00… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 338-26 | resolution | 2026 Budget Transfer / Department of Revenue and Finance / Total: $12,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.4 |
| 2026-11-05 | RES 339-26 | resolution | 2026 Budget Transfer / Department of Public Safety / Total: $15,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.5 |
| 2026-11-05 | RES 340-26 | resolution | 2026 Budget Transfer / Mayor's Office / Department of Public Affairs and Health / Total: $6,700.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | RES 341-26 | resolution | Professional Services Contract / Inglesino Taylor, LLC / Legal Counsel to Advice and Represent the Township Regarding Board Agendas and Legal Matters / Total: $20,000.00 | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.6 |
| 2026-11-05 | ORD 3627 | ordinance_intro | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICLE VII ("SPECIAL ZONES… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.2 |
| 2026-11-05 | ORD 3628 | ordinance_intro | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICLE II ("PARKING ON CER… | `2026-11-05_agenda_BOC_Agenda_-_11-5-26_caef91.pdf` p.2 |
| 2026-12-01 | RES 342-26 | resolution | Contract Award / Millennium Strategies, LLC. / Grant Consulting Services / January 1, 2027 through December 31, 2027 / Not to exceed: $43,200.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | RES 343-26 | resolution | Contract Award / The Banker Group, LLC / Consulting Services Related to Various Redevelopment Projects with the Township / February 6, 2027 through December 31, 2027 / N… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | RES 344-26 | resolution | Refund overpayment of 2026 taxes / 789 Bloomfield Avenue, 132 Stratford Drive, 171 Oak Ridge Avenue, & 11 Montclair Avenue / Total: $29,559.02 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | RES 345-26 | resolution | Authorize the Township of Nutley to apply for a New Jersey Department of Community Affairs Grant for FY2027 to replace sidewalks and curbs on Franklin Avenue between Che… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 346-26 | resolution | Amend Resolution No. 219-26 to certify the funds from Budget Account 6-01-208-206 only for the contract with Primepoint, LLC. | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 347-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for air conditioning, heating, and refrigeration service and purchase contract / To be received by Friday, Dec… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 348-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for surplus vehicle / 2013 Ford Explorer XLT / To be received by Friday, December 11, 2026 at 11:00 a.m., prev… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 349-26 | resolution | Chapter 159 insertion of items or revenue in the 2026 budget / 2026 NJSTF William J Porter Community Tree Project Award / Total: $850.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 350-26 | resolution | 2026 Budget Transfer / Department of Parks and Public Property / Total: $100,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 351-26 | resolution | Contract Award / Visual Computer Solutions, Inc. / Renewal and Maintenance of Time Clocks and Attendance Equipment / November 1, 2026 through October 31, 2027 / Not to e… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 352-26 | resolution | Contract Award / DNT Electric / Electrical Services / Not to exceed: $70,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 353-26 | resolution | Refund recreation fees / Total: $665.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 354-26 | resolution | Contract Award / World Insurance Association, LLC/Searle / Consulting and Risk Manager / Not to exceed: $60,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 355-26 | resolution | Contract Award / World Insurance Association, LLC/Searle / Insurance Accident and Safety Review / January 1, 2027 through December 31, 2027 / Not to exceed: $10,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 356-26 | resolution | Chapter 159 insertion of items or revenue in the 2026 budget / NJDOT-Nutley Schools Intersection Improvement Project / Total: $402,901.92 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 357-26 | resolution | Designate Salvatore Ferraro as the Recycling Coordinator for the Township | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 358-26 | resolution | Authorize the execution of a Municipal Services Agreement with Cambridge Heights at the Nutley Umbrella Association, Inc. for year 2027 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 359-26 | resolution | Contract Award / Environmental Renewal, LLC / Acceptance and Recycling of Vegetative Waste / Not to exceed: $80,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 360-26 | resolution | Contract Award / F. Basso Jr. Rubbish Removal, Inc. / No-mingled Recycling Collection Servies / Not to exceed: $345,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 361-26 | resolution | Authorize free two-hour parking from December 16, 2026 through January 1, 2027 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 362-26 | resolution | Contract Award / Integrity Recycling and Waste Solutions, Inc / Marketing of Recyclable Materials / Not to exceed: $60,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 363-26 | resolution | Change Order No. 1 / Schifano Construction Corp. / 2026 Brookdale Avenue Road Resurfacing Milling and Paving Project / Total increase: $803.33 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 364-26 | resolution | Chapter 159 insertion of items or revenue in the 2026 budget / Belleville Township - Training Reimbursement Local Grant / Total: $60,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 365-26 | resolution | Authorize the Township of Nutley through the Nutley Police Department to participate in the Defense Logistics Agency, Law Enforcement Support Office 1033 Program to enab… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 366-26 | resolution | Approve various raffle applications | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 367-26 | resolution | Professional Services Contract Award / O'Toole Scrivo / Legal Counsel for ON3 Redevelopment Area / January 1, 2027 through December 31, 2027 / Not to exceed: $35,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | RES 368-26 | resolution | Appoint Raymond B. Reddin as the Municipal Township Prosecutor / Term: January 1, 2027 through December 31, 2027 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.6 |
| 2026-12-01 | RES 369-26 | resolution | Appoint Joseph Donatiello as the Municipal Township Public Defender / Term: January 1, 2027 through December 31, 2027 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.6 |
| 2026-12-01 | RES 370-26 | resolution | Refund overpayment of water charges / 24 Coeyman Avenue / Total: 162.74 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 371-26 | resolution | Reject a bid for recreation uniforms, equipment and supplies | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 372-26 | resolution | Reject a bid for plumbing service and purchase / Authorize the Municipal Clerk to advertise sealed bids for plumbing service and purchase / To be received by Friday, Dec… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 373-26 | resolution | Budget Transfer / Department of Revenue and Finance / Total: $67,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.4 |
| 2026-12-01 | RES 374-26 | resolution | Budget Transfer / Department of Public Affairs and Health / Total: $13,000.00 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.6 |
| 2026-12-01 | RES 375-26 | resolution | Contract Award / Friend & Wenzel, LLC / Special Counsel / January 1, 2027 through December 2027 / Not to exceed: $15,000.00. | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.5 |
| 2026-12-01 | ORD 3627 | ordinance_adopt | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICLE VII ("SPECIAL ZONES… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | ORD 3628 | ordinance_adopt | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICLE II ("PARKING ON CER… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | ORD 3629 | ordinance_intro | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE OF NEW JERSEY, EFFECTIVE JANUARY 1, 2026 / NON-UNION… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.2 |
| 2026-12-01 | ORD 3632 | ordinance_intro | AN ORDINANCE PROVIDING FOR FRANKLIN AVENUE SIDEWALK IMPROVEMENTS, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY, APPROPRIATING $300,000.0… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.2 |
| 2026-12-01 | ORD 3633 | ordinance_intro | AN ORDINANCE PROVIDING FOR INFRASTRUCTURE IMPROVEMENTS AT FATHER GLOTZBACH PARK, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY APPROPRIAT… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.2 |
| 2026-12-01 | ORD 3634 | ordinance_intro | J. EVANS AN ORDINANCE TO AMEND CHAPTER 685 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "WATER" AND, MORE SPECIFICALLY, ARTICLE I, REGULATIONS AND RATES PUBLIC HEARIN… | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-01 | ORD 3635 | ordinance_intro | AN ORDINANCE TO AMEND CHAPTER 585 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "SEWER" AND, MORE SPECIFICALLY, AMENDING ARTICLE VII PUBLIC HEARING DECEMBER 15, 2026 | `2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf` p.3 |
| 2026-12-15 | RES 378-26 | resolution | Approve various raffle applications | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 379-26 | resolution | Contract Award / IPS Group Inc. / Proprietary parking management, equipment, software, maintenance, and related services through the OMNIA Partners Cooperative Purchasin… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 380-26 | resolution | Contract Award / Pennoni Associates, Inc. / General engineering services / January 1, 2027 through December 31, 2027 / Not to exceed: $165,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 381-26 | resolution | Contract Award / TNT Construction Group / Roofing service and purchase / January 1, 2027 through December 31, 2027 / Not to exceed: $90,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 382-26 | resolution | Refund overpayment of water charges / 180 Mountainview Avenue / Total: $41.38 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 383-26 | resolution | Designate Eleni Pettas as Public Agency Compliance Officer | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 384-26 | resolution | Contract Award / Bruno Associates, Inc. / Municipal land law use / January 1, 2027 through December 31, 2027 / Not to exceed: $10,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 385-26 | resolution | Establish a Petty Cash account for 2027 in the amount of $650.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 386-26 | resolution | Contract Award / FAR Planning LLC. / Provide plan and technical review services in connection with the Franklin Avenue redevelopment area / January 1, 2027 through Decem… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.6 |
| 2026-12-15 | RES 387-26 | resolution | Contract Award / Gaccione & Pomaco, P.C. / Outside litigation counsel to represent the Township in the matter of Malik Saqib vs Township of Nutley Zoning Board, Docket N… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.6 |
| 2026-12-15 | RES 388-26 | resolution | Authorize the Township to apply for the Community Development Block Grant for the year of 2027 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 389-26 | resolution | Refund overpayment of 2026 property taxes / 101 River Road B-3 & 28 Ackerman Street / Total: $5,223.05 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 390-26 | resolution | Resolution of the Township of Nutley, authorizing memorandum of Agreement between the Township of Nutley Fire Department and the City of Passaic Fire Department reciproc… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 391-26 | resolution | Emergency Medical Services for EMS & Fire Department from a qualified medical director/ Dr. Mathew Letizia/ January 1, 2027 through December 31, 2027 / Not to exceed $6,… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 392-26 | resolution | Resolution requesting approval of items of revenue and appropriation Chapter 159 FY26 Drive Sober or Get Pulled Over Statewide Labor Day Crackdown / $7,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 393-26 | resolution | Resolution requesting approval of items of revenue and appropriation Chapter 159 FY26/ National Opiod Settlements/ $19,638.10 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 394-26 | resolution | Resolution of the Board of Commissioners of the Township of Nutley amending resolution authorizing the engagement of Inglesino & Taylor, LLC., as counsel for the Townshi… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | RES 395-26 | resolution | Contract Renewal / Gold Type Business Machine, Inc. / Software for electronic ticketing / January 1, 2027 through December 31, 2027 / Not to exceed: $45,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 396-26 | resolution | Contract Award / Jobs4Blue / Services relating to off-duty employment of Police Department personnel / January 15, 2027 through January 15, 2028 / No cost to the Township | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 397-26 | resolution | Contract Award / O'Toole Scrivo, LLC. / Legal counsel for ON3 redevelopment area / January 1, 2027 through December 31, 2027 / Not to exceed: $35,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.6 |
| 2026-12-15 | RES 398-26 | resolution | 2026 Budget Transfer / Department of Public Safety / Total: $97,600.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 399-26 | resolution | 2026 Budget Transfer / Department of Public Affairs & Health / Total: $200.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.6 |
| 2026-12-15 | RES 400-26 | resolution | 2026 Budget Transfer / Department of Public Works - Total: $108,400.00 / Water & Sewer Utility - Total: $3,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 401-26 | resolution | 2026 Budget Transfer / Department of Revenue and Finance / Total: $11,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 402-26 | resolution | 2026 Budget Transfer / Department of Parks & Public Property / Total: $124,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 403-26 | resolution | Refund recreation fees / Total: $545.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 404-26 | resolution | Contract Award / J. Harris Academy of Police Training / Train and educate Police in the Nutley Police Department with the most up-to-date information / January 1, 2027 t… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 405-26 | resolution | Change Order No. 1 / Hunter Technologies / SIP Trunks for Voice over IP Calling / Total increase: $1,780.56 annually | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 406-26 | resolution | Contract Award / Lexipol, LLC. / Training and educating Police Officers through Lexipol, LLC. / January 1, 2027 through December 31, 2027 / Not to exceed: $9,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 407-26 | resolution | Authorize the Township of Nutley's licensed sewer operator to sign the New Jersey Department of Environmental Protection Treatment Works Approval application for sanitar… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 408-26 | resolution | Authorize the Municipal Clerk to advertise for sealed bids for Police and Crossing Guard Uniforms, to be received by Tuesday, December 29, 2026, 11:00 a.m. prevailing ti… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 409-26 | resolution | Chapter 159 insertion of items or revenue in the 2026 budget / 2027 NJ State Budget Appropriation - Capital Improvements - Infrastructure Upgrades / $400,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 410-26 | resolution | Contract Award / Pro Phoenix / Maintenance of fire records / January 1, 2027 through December 31, 2027 / Not to exceed: $6,184.56 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | RES 411-26 | resolution | Change Order No. 1 / Advanced Mechanical Corp. / Heating, air conditioning, and refrigeration services / Total increase: $24,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 412-26 | resolution | Contract Award / Advanced Mechanical Corp. / Heating, air conditioning, and refrigeration services / Not to exceed: $120,000.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 413-26 | resolution | Award of Surplus Vehicle Bid to Central Baseball / 2013 Ford Explorer / Bid amount: $801.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.4 |
| 2026-12-15 | RES 414-26 | resolution | Chapter 159 insertion of items or revenue in the 2026 budget / Pedestrian Safety Grant (Federal) 2027 / $19,950.00 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.5 |
| 2026-12-15 | ORD 3629 | ordinance_adopt | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE OF NEW JERSEY, EFFECTIVE JANUARY 1, 2026 / NON-UNION… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.2 |
| 2026-12-15 | ORD 3632 | ordinance_adopt | AN ORDINANCE PROVIDING FOR FRANKLIN AVENUE SIDEWALK IMPROVEMENTS, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY, APPROPRIATING $300,000.0… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | ORD 3633 | ordinance_adopt | AN ORDINANCE PROVIDING FOR INFRASTRUCTURE IMPROVEMENTS AT FATHER GLOTZBACH PARK, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY APPROPRIAT… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | ORD 3634 | ordinance_adopt | AN ORDINANCE TO AMEND CHAPTER 685 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "WATER" AND, MORE SPECIFICALLY, ARTICLE I, REGULATIONS AND RATES INTRODUCED DECEMBER 1,… | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |
| 2026-12-15 | ORD 3635 | ordinance_adopt | AN ORDINANCE TO AMEND CHAPTER 585 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "SEWER" AND, MORE SPECIFICALLY, AMENDING ARTICLE VII INTRODUCED DECEMBER 1, 2026 | `2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.3 |


### Ordinances adopted, by the Clerk's notices

| Meeting | Ordinance | Roll call the notice prints | Notice | Note |
|---|---|---|---|---|
| 2026-12-01 | 3627: AN ORDINANCE TO AMENDA AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICL… | EVANS AYE, KELLY AYE, PETRACCO AYE, TUCCI AYE, SCARPELLI AYE | `undated_public_notice_Public_Notices_Ordinance_3627_Adoption_Ord_3627_Adopt_53fa5e.pdf` p.1 |  |
| 2026-12-01 | 3628: AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC", PARTICULARLY ARTICLE… | EVANS AYE, KELLY AYE, PETRACCO AYE, TUCCI AYE, SCARPELLI AYE | `undated_public_notice_Public_Notices_Ordinance_3628_Adoption_Ord_3628_Adopt_eaeccd.pdf` p.1 |  |
| 2026-12-15 | 3629: AN ORDINANCE TO AMENDING ORDINANCE NO. 3620 ADOPTED ON AUGUST 8, 2026, ESTABLISHING THE SALARIES OF NON-UNION EMPLOYEES OF THE TOWNSHIP OF NUTLEY, CO… | EVANS AYE, KELLY AYE, PETRACCO AYE, TUCCI AYE, SCARPELLI AYE | `undated_public_notice_Public_Notices_Ordinance_3629_Adoption_54d3e4.pdf` p.6 | The adopted ordinance itself, posted as the notice; the certification below its Record of Vote is unsigned. |
| 2026-12-15 | 3632: ORDINANCE PROVIDING FOR FRANKLIN AVENUE SIDEWALK IMPROVEMENTS, IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW JERSEY, APPROPR… | EVANS AYE, KELLY AYE, PETRACCO AYE, TUCCI AYE, SCARPELLI AYE | `undated_public_notice_Public_Notices_Ordinance_3632_Adoption_b8ca94.pdf` p.1 | The adopted ordinance itself, posted as the notice; the certification below its Record of Vote is unsigned. |
| 2026-12-15 | 3633: ORDINANCE PROVIDING FOR INFRASTRUCTURE IMPROVEMENTS AT FATHER GLOTZBACH PARK , IN AND BY THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, STATE OF NEW… | EVANS AYE, KELLY AYE, PETRACCO AYE, TUCCI AYE, SCARPELLI AYE | `undated_public_notice_Public_Notices_Ordinance_3633_Adoption_72466c.pdf` p.1 | The adopted ordinance itself, posted as the notice; the certification below its Record of Vote is unsigned. |


### Contracts, extensions and change orders, by the Clerk's notices

| Meeting | Resolution | Kind | With | Work | Term | Amount as printed | Notice |
|---|---|---|---|---|---|---|---|
| 2026-11-05 | RES 293-26 | contract | Hawkins, Delafield, & Wood, LLP | Township bond counsel | January 1, 2027 through December 31, 2027 | Not to exceed $17,500.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 294-26 | contract | O'Toole Scrivo, LLC | Municipal tax counsel concerning Municipal Tax Appeals | January 1, 2027 through December 31, 2027 | Not to exceed: $42,000.000 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 295-26 | contract | Law Offices of Antonelli, Kantor, and Rivera | To provide labor counsel | January 1, 2027 through December 31, 2027 | Not to exceed: $75,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 296-26 | contract | NW Financial Group, LLC | Continuing disclosure services | January 1, 2027 through December 31, 2027 | Not to exceed: $1,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 297-26 | contract | Inglesino & Taylor, LLC | General legal issues / Open Public Records Act (OPRA) and Open Public Meetings Act (OPMA) | January 1, 2027 through December 31, 2027 | Not to exceed: $75,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 298-26 | contract | Nisivoccia, LLP | Annual audit of the Township's books, accounts, and financial transactions | January 1, 2027 through December 31, 2027 | Not to exceed: $182,070.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 299-26 | contract | Hendricks Appraisal Company, LLC | Real estate appraiser | January 1, 2027 through December 31, 2027 | Not to exceed: $25,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 304-26 | extension | Tree Plus Inc. | Tree removal services | January 1, 2027 through December 31, 2027 | Not to exceed: $40,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 306-26 | contract | O'Toole Scrivo, LLC | Outside counsel for employment matters | January 1, 2027 through December 31, 2027 | Not to exceed: $25,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 308-26 | contract | Inglesino & Taylor, LLC | Legal counsel for Affordable Housing | January 1, 2027 through December 31, 2027 | Not to exceed: $15,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 309-26 | contract | NW Financial Group, LLC | Consulting for compliance and procedural issues involving American Rescue Plan funds | January 1, 2027 through December 31, 2027 | Not to exceed: $1,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 311-26 | contract | County of Union Cooperative Pricing Program | Purchases of goods and services from approved co-op vendor | January 1, 2027 through December 31, 2027 | No contract amount until goods and services are ordered | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 312-26 | contract | Ocean Computer Group | Purchase support hours for as-needed IT security services | January 1, 2027 through December 31, 2027 | Not to exceed: $5,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.2 |
| 2026-11-05 | RES 313-26 | contract | CDW Government | Carbon Black antivirus software licensing | October 31, 2026 through October 30, 2027 | Not to exceed: $10,485.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 314-26 | contract | CDW Government | VEEAM backup software for daily data backup | December 26, 2026 through December 25, 2027 | Not to exceed: $2,225.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 317-26 | contract | Ricci Planning | Planning expert for zoning Ordinance revisions | January 1, 2027 through December 31, 2027 | Not to exceed: $5,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 328-26 | contract | Arbor Hills | Reimbursement for solid waste collection and disposal | January 1, 2027 through December 31, 2026 | Not to exceed $18,144.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 329-26 | extension | Badger Meter, Inc. | Operation, reliability, and functionality of the Township's water meter reading and billing system |  | $88,059.20 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 330-26 | extension | Edmunds Govtech, Inc. | Support and maintenance of proprietary software for Township financial, utility, billing, tax collection, and account services | January 1, 2027 through December 31, 2027 | Not to exceed $26,500.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-11-05 | RES 331-26 | agreement | Northwest Essex Community Healthcare Network | Bi-annual grants of funds from the Township of Nutley for behavioral healthcare services rendered to Nutley residents | January 1, 2027 through December 31, 2027 | $20,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.4 |
| 2026-11-05 | RES 332-26 | agreement | New Jersey Association for Retarded Citizens Essex County Unit Inc. | The ARC provides services for mentally retarded individuals and their families in Nutley | January 1, 2027 through December 31, 2027 | $1,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.4 |
| 2026-11-05 | RES 336-26 | agreement | Borough of North Arlington Police Department | Police pistol range facilities use | January 1, 2027 through December 31, 2027 | $2,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.4 |
| 2026-11-05 | RES 337-26 | agreement | Nutley Family Service Bureau | Food bank and general services for Nutley residents | January 1, 2027 through December 31, 2027 | $65,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.4 |
| 2026-12-01 | RES 342-26 | contract | Millennium Strategies, LLC | Grant consulting services | January 1, 2027 through December 31, 2027 | Not to exceed $43,200.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 343-26 | contract | The Banker Group LLC | Consulting services related to various redevelopment projects with the Township | February 6, 2027 through December 31, 2027 | Not to exceed $35,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 351-26 | contract | Visual Computer Solutions, Inc. | Renewal and maintenance of time clocks and attendance equipment | November 1, 2026 through October 31, 2026 | Not to exceed $4,213.55 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 352-26 | contract | DNT Electric | Electrical services | January 1, 2027 through December 31, 2027 | Not to exceed: $70,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 354-26 | contract | World Insurance Assoc., LLC/Searle | Consultant and risk manager |  | Not to exceed: $60,000.00 - Paid by the Suburban Metro Joint Insurance Fund | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 355-26 | contract | World Insurance Assoc., LLC/Seale | Insurance accident and safety review board meetings |  | Not to exceed $10,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |
| 2026-12-01 | RES 358-26 | agreement | Cambridge Heights at Nutley Umbrella Associations, Inc |  | January 1, 2027 through December 31, 2027 |  | `undated_public_notice_Public_Notices_2027_Municipal_Services_Agreement_-_Cambridge_Heights_at_Nuitley__ce272c.pdf` p.1 |
| 2026-12-01 | RES 359-26 | contract | Environmental Renewal, LLC. | Acceptance and recycling of vegetative waste |  | Not to exceed: $80,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.2 |
| 2026-12-01 | RES 360-26 | contract | F. Basso Jr. Rubbish Removal, Inc. | Co-mingled recycling collection services | February 1, 2027 through January 31, 2028 | $345,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.2 |
| 2026-12-01 | RES 362-26 | contract | Integrity Recycling and Waste Solutions, Inc. | Marketing of recyclable materials | January 1, 2027 through December 31, 2027 | $60,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.2 |
| 2026-12-01 | RES 363-26 | change order No. 1 to RES 126-26 | Schifano Construction Corp. | 2026 Brookdale Avenue resurfacing milling and paving project |  | $803.33 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.2 |
| 2026-12-01 | RES 375-26 | contract | Friend and Wenzel, LLC. | Special counsel | January 1, 2027 through December 31, 2027 | Not to exceed: $15,000.00 | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.2 |
| 2026-12-15 | RES 379-26 | contract | IPS Group Inc. | Proprietary parking management, equipment, software, maintenance, and related services through the OMNIA Partners Cooperative Pur… | January 1, 2027 through December 31, 2027 | Not to exceed $50,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.1 |
| 2026-12-15 | RES 380-26 | contract | Pennoni Associates, Inc. | General engineering services | January 1, 2027 through December 31, 2027 | Not to exceed $165,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.1 |
| 2026-12-15 | RES 381-26 | contract | TNT Construction Group | Roofing service and purchase | January 1, 2027 through December 31, 2027 | Not to exceed $90,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.1 |
| 2026-12-15 | RES 384-26 | contract | Bruno and Ferraro Counselors at Law Associates | legal advice and services in connection with the Municipal Land Use Law | January 1, 2027 through December 31, 2027 | Not to exceed $10,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.1 |
| 2026-12-15 | RES 386-26 | contract | FAR Planning LLC. | Provide plan and technical review services in connection with the Franklin Avenue redevelopment area | January 1, 2027 through December 31, 2027 | Not to exceed $15,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.1 |
| 2026-12-15 | RES 387-26 | contract | Gaccione & Pomaco, P.C. | Outside litigation counsel to represent the Township in the matter of Malik Saqib vs Township of Nutley Zoning Board, Docket No.… | January 1, 2027 through December 31, 2027 | Not to exceed $7,500.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 391-26 | contract | Dr. Matthew Letizia | Emergency medical services for EMS & Fire Department from a qualified medical director | January 1, 2027 through December 31, 2027 | Not to exceed: $6,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 395-26 | contract | Gold Type Business Machine, Inc. | Software for electric ticketing | January 1, 2027 through December 31, 2027 | Not to exceed $45,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 396-26 | contract | Jobs4Blue (Visual Computer Solutions, VCS) | Services relating to off-duty employment of Police Department personnel | January 15, 2027 through January 15, 2028 | No cost to the Township | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 397-26 | contract | O'Toole Scrivo, LLC. | Counsel for the Township of Nutley for the On3 redevelopment area | January 1, 2027 through December 31, 2027 | Not to exceed $35,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 404-26 | contract | J. Harris Academy of Police Training | Train and educate Police in the Nutley Police Department with the most up-to- date information | January 1, 2027 through December 31, 2027 | Not to exceed $7,800.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.2 |
| 2026-12-15 | RES 405-26 | change order No. 1 to RES 145-26 | Hunter Technologies | SIP Trunks for Voice over IP Calling |  | $1,780.56 annually | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.3 |
| 2026-12-15 | RES 406-26 | contract | Lexipol, LLC. | Training and educating Police Officers through Lexipol, LLC. | January 1, 2027 through December 31, 2027 | Not to exceed $9,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.3 |
| 2026-12-15 | RES 410-26 | contract | Pro Phoenix | Maintenance of fire records | January 1, 2027 through December 31, 2027 | Not to exceed $6,184.56 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.3 |
| 2026-12-15 | RES 411-26 | change order No. 1 to RES 290-25 | Advanced Mechanical Corp. | Additional heating, air conditioning and refrigeration service |  | $24,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.3 |
| 2026-12-15 | RES 412-26 | contract | Advanced Mechanical Corp. | Heating, air conditioning and refrigeration service and purchase | January 1, 2027 through December 31, 2027 | Not to exceed $120,000.00 | `undated_public_notice_Public_Notices_Contracts_and_Change_Orders_Awarded_-_December_15_2026_Contracts__d3fff5.pdf` p.3 |


### Vote records

Votes in the ledger dated on or after 2026-11-05: **25**, all from the Clerk's adoption notices. Vote forms posted with no marks: 2026-11-05: 49 forms in `2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf`; 2026-12-01: 1 forms in `2026-12-01_ordinance_BOC_Ord_3627_-_Adopt_e67a50.pdf`; 2026-12-01: 1 forms in `2026-12-01_ordinance_BOC_Ord_3628_-_Adopt_19eb7d.pdf`. Until minutes or marked forms are posted, no member's vote on the resolutions of these meetings can be stated.


## 8. Inconsistencies found in the Township's own documents

### 8.1 Files posted more than once under different names: 71

Each is counted once (the `document_copies` table). Rules: `identical_text` = the same words; `same_packet_ocr` = the portal and archive scans of one packet.

| Posted file | Repeats | Rule |
|---|---|---|
| `2010-02-16_agenda_Agenda_16ac14.pdf` | `2010-02-02_minutes_Minutes_3f7305.pdf` | same_packet_ocr |
| `2016-01-05_resolution_BOC_Resolutions_-_1-5-16_0534d1.pdf` | `2016-01-05_resolution_Resolutions_347e4b.pdf` | same_packet_ocr |
| `2016-01-19_agenda_BOC_Agenda_-_1-19-16_74f1e9.pdf` | `2016-01-19_agenda_Agenda_ebdf59.pdf` | same_packet_ocr |
| `2016-01-19_proclamation_Proclamations_fc55a8.pdf` | `2016-01-19_proclamation_BOC_Proclamations_-_1-19-16_3113e1.pdf` | identical_text |
| `2016-01-19_resolution_BOC_Resolutions_-_1-19-16_01988e.pdf` | `2016-01-19_resolution_Resolutions_0f7d87.pdf` | same_packet_ocr |
| `2016-02-02_agenda_Agenda_e7c85d.pdf` | `2016-02-02_agenda_BOC_Agenda_-_2-2-16_1ab6e0.pdf` | same_packet_ocr |
| `2016-02-02_resolution_BOC_Resolutions_-_2-2-16_b20781.pdf` | `2016-02-02_resolution_Resolutions_d4e3d2.pdf` | same_packet_ocr |
| `2016-02-16_resolution_Resolutions_6f4ffa.pdf` | `2016-02-16_resolution_BOC_Resolutions_-_2-16-16_0a9718.pdf` | same_packet_ocr |
| `2016-03-01_resolution_BOC_Resolutions_-_3-1-16_d0a9eb.pdf` | `2016-03-01_resolution_Resolutions_3764db.pdf` | same_packet_ocr |
| `2016-03-15_resolution_BOC_Resolutions_-_3-15-16_dd37e3.pdf` | `2016-03-15_resolution_Resolutions_20aae6.pdf` | same_packet_ocr |
| `2016-04-05_resolution_BOC_Resolutions_-_4-5-16_d8a985.pdf` | `2016-04-05_resolution_Resolutions_0dd315.pdf` | same_packet_ocr |
| `2016-04-19_proclamation_Proclamations_b677dd.pdf` | `2016-04-19_proclamation_BOC_Proclamation_-_4-19-16_02a9b0.pdf` | identical_text |
| `2016-04-19_resolution_Resolutions_de9821.pdf` | `2016-04-19_resolution_BOC_Resolutions_-_4-19-16_163ca7.pdf` | same_packet_ocr |
| `2016-05-03_proclamation_Proclamations_8ac91e.pdf` | `2016-05-03_proclamation_BOC_Proclamations_-_5-3-16_bc1b03.pdf` | same_packet_ocr |
| `2016-05-03_resolution_Resolutions_d5c118.pdf` | `2016-05-03_resolution_BOC_Resolutions_-_5-3-16_2fae7b.pdf` | same_packet_ocr |
| `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_3da995.pdf` | `2016-05-17_resolution_Resolutions_76608d.pdf` | same_packet_ocr |
| `2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` | `2016-05-17_resolution_Resolutions_b9493b.pdf` | same_packet_ocr |
| `2016-06-08_ordinance_Ord_3338_Intro_4c9a20.pdf` | `2016-06-08_ordinance_BOC_Ord_3338_Intro_845b97.pdf` | identical_text |
| `2016-06-08_ordinance_Ord_3339_Intro_57195f.pdf` | `2016-06-08_ordinance_BOC_Ord_3339_Intro_272aa0.pdf` | identical_text |
| `2016-06-08_ordinance_Ord_3340_Intro_4484aa.pdf` | `2016-06-08_ordinance_BOC_Ord_3340_Intro_6df6de.pdf` | identical_text |
| `2016-06-08_resolution_BOC_Resolutions_-_6-8-16_e78929.pdf` | `2016-06-08_resolution_Resolutions_cc499a.pdf` | same_packet_ocr |
| `2016-06-21_ordinance_Ord_3341_Intro_944d4d.pdf` | `2016-06-21_ordinance_BOC_Ord_3341_Intro_058a41.pdf` | identical_text |
| `2016-06-21_proclamation_Proclamation_07b546.pdf` | `2016-06-21_proclamation_BOC_Proclamation_-_6-21-16_be5a9d.pdf` | identical_text |
| `2016-06-21_resolution_Resolutions_a1a73a.pdf` | `2016-06-21_resolution_BOC_Resolutions_-_6-21-16_46af84.pdf` | same_packet_ocr |
| `2016-07-05_agenda_BOC_Agenda_-_7-5-16_1de1c5.pdf` | `2016-07-05_agenda_Agenda_2044d3.pdf` | same_packet_ocr |
| `2016-07-05_resolution_Resolutions_4ccbc6.pdf` | `2016-07-05_resolution_BOC_Resolutions_-_7-5-16_9d0c2d.pdf` | same_packet_ocr |
| `2016-07-12_resolution_BOC_Resolutions_-_7-12-16_d97fb3.pdf` | `2016-07-12_resolution_Resolutions_695dcd.pdf` | same_packet_ocr |
| `2016-07-19_resolution_BOC_Resolutions_-_7-19-16_c24d44.pdf` | `2016-07-19_resolution_Resolutions_0a5047.pdf` | same_packet_ocr |
| `2016-11-01_ordinance_Ord_3350_Adopt_4916c3.pdf` | `2016-10-04_ordinance_Ord_3350_Intro_a5e6ad.pdf` | identical_text |
| `2016-12-06_ordinance_Ord_3349_Adopt_481ead.pdf` | `2016-11-01_ordinance_Ord_3349_Intro_788140.pdf` | identical_text |
| `2017-01-17_ordinance_Ord_3351_Adopt_423fc4.pdf` | `2016-12-29_ordinance_Ord_3351_Intro_b36c6f.pdf` | identical_text |
| `2017-05-02_ordinance_d_3357_Adopt_1ed1d8.pdf` | `2017-04-04_ordinance_Ord_3357_Intro_00221f.pdf` | identical_text |
| `2019-03-05_ordinance_Ord_3415_Adopt_477a80.pdf` | `2019-02-05_ordinance_Ord_3415_Intro_f25767.pdf` | identical_text |
| `2019-05-21_ordinance_Ord_3419_Adopt_646e2d.pdf` | `2019-04-16_ordinance_Ord_3419_Intro_e497f9.pdf` | identical_text |
| `2019-07-16_ordinance_Ord_3421_Adopt_7cb2b7.pdf` | `2019-06-18_ordinance_Ord_3421_Intro_7878ae.pdf` | identical_text |
| `2019-08-06_ordinance_Ord_3422_Adopt_18413e.pdf` | `2019-07-02_ordinance_Ord_3422_Intro_c88106.pdf` | identical_text |
| `2019-08-06_ordinance_Ord_3423_Adopt_a988c3.pdf` | `2019-07-02_ordinance_Ord_3423_Intro_fc48cf.pdf` | identical_text |
| `2019-08-06_ordinance_Ord_3424_Adopt_f94bdc.pdf` | `2019-07-02_ordinance_Ord_3424_Intro_fe457c.pdf` | identical_text |
| `2019-08-06_ordinance_Ord_3425_Adopt_4d4770.pdf` | `2019-07-02_ordinance_Ord_3425_Intro_857366.pdf` | identical_text |
| `2019-10-15_ordinance_Ord_3427_Adopt_f6b686.pdf` | `2019-09-17_ordinance_Ord_3427_Intro_1fa053.pdf` | identical_text |
| `2019-10-15_ordinance_Ord_3428_Adopt_f8d845.pdf` | `2019-09-17_ordinance_Ord_3428_Intro_18a07f.pdf` | identical_text |
| `2020-03-17_ordinance_Ord_3438_Adopt_188d2c.pdf` | `2020-02-18_ordinance_Ord_3438_Intro_ef1b0b.pdf` | identical_text |
| `2020-04-07_ordinance_Ord_3440_Adopt_0a7797.pdf` | `2020-03-17_ordinance_Ord_3440_Intro_c7b7cb.pdf` | identical_text |
| `2020-09-01_ordinance_Ord_3450_Adopt_ee4855.pdf` | `2020-08-11_ordinance_Ord_3450_Intro_532556.pdf` | identical_text |
| `2020-10-20_ordinance_Ord_3454_Adopt_da0654.pdf` | `2020-09-15_ordinance_Ord_3454_Intro_7bf327.pdf` | identical_text |
| `2020-11-05_ordinance_Ord_3455_Adopt_6ed2a6.pdf` | `2020-10-06_ordinance_Ord_3455_Intro_ac4d44.pdf` | identical_text |
| `2020-11-05_ordinance_Ord_3456_Adopt_3ec9aa.pdf` | `2020-10-06_ordinance_Ord_3456_Intro_f446ea.pdf` | identical_text |
| `2020-11-05_ordinance_Ord_3457_Adopt_fce485.pdf` | `2020-10-06_ordinance_Ord_3457_Intro_82cf47.pdf` | identical_text |
| `2020-11-05_ordinance_Ord_3458_Adopt_0f6f46.pdf` | `2020-10-06_ordinance_Ord_3458_Intro_403684.pdf` | identical_text |
| `2020-11-17_ordinance_Ord_3460_Adopt_ea4761.pdf` | `2020-10-20_ordinance_Ord_3460_Intro_dcf9e5.pdf` | identical_text |
| `2021-05-04_ordinance_BOC_Ord_3470_Adopt_728dd7.pdf` | `2021-04-06_ordinance_BOC_Ord_3470_Intro_ac6a38.pdf` | identical_text |
| `2022-01-18_ordinance_BOC_Ord_3484_Adopt_b0e3c6.pdf` | `2021-12-21_ordinance_BOC_Ord_3484_Intro_a20d0d.pdf` | identical_text |
| `2022-02-15_report_Shade_Tree_-_January_2022_38a683.pdf` | `2022-02-01_report_January_2022_-_Shade_Tree_Report_525396.pdf` | identical_text |
| `2022-03-01_ordinance_BOC_Ord_3487_Adopt_af7645.pdf` | `2022-02-01_ordinance_BOC_Ord_3487_Intro_59515c.pdf` | identical_text |
| `2022-08-16_ordinance_BOC_Ord_3497_Adopt_972f78.pdf` | `2022-07-19_ordinance_BOC_Ord_3497_Intro_61eee3.pdf` | identical_text |
| `2022-08-16_ordinance_BOC_Ord_3498_Adopt_eff310.pdf` | `2022-07-19_ordinance_BOC_Ord_3498_Intro_e3d19a.pdf` | identical_text |
| `2023-01-03_ordinance_BOC_Ord_3506_Adopt_c86015.pdf` | `2022-12-06_ordinance_BOC_Ord_3506_Intro_e96140.pdf` | identical_text |
| `2023-04-04_ordinance_BOC_Ord_3511_Adopt_6c5296.pdf` | `2023-03-07_ordinance_BOC_Ord_3511_Intro_879609.pdf` | identical_text |
| `2023-05-02_ordinance_BOC_Ord_3512_Adopt_c54dce.pdf` | `2023-04-04_ordinance_BOC_Ord_3512_Intro_38a58a.pdf` | identical_text |
| `2023-07-18_ordinance_BOC_Ord_3525_Intro_af11e0.pdf` | `2023-07-18_ordinance_BOC_Ord_3524_Intro_1126e5.pdf` | identical_text |
| `2024-05-07_ordinance_BOC_Ord_3548_Adopt_ba27fa.pdf` | `2024-04-02_ordinance_BOC_Ord_3548_Intro_02c822.pdf` | identical_text |
| `2025-05-06_ordinance_BOC_Ord_3581_-_Adopt_c69de0.pdf` | `2025-04-01_ordinance_BOC_Ord_3581_-_Intro_a9cbd0.pdf` | identical_text |
| `2025-05-06_ordinance_BOC_Ord_3581_-_IAdopt_36f418.pdf` | `2025-04-01_ordinance_BOC_Ord_3581_-_Intro_a9cbd0.pdf` | identical_text |
| `2025-05-06_ordinance_BOC_Ord_3582_-_Adopt_98e494.pdf` | `2025-04-01_ordinance_BOC_Ord_3582_-_Intro_347125.pdf` | identical_text |
| `2025-05-06_ordinance_BOC_Ord_3583_-_Adopt_f3587f.pdf` | `2025-04-01_ordinance_BOC_Ord_3583_-_Intro_47b420.pdf` | identical_text |
| `2025-05-06_ordinance_BOC_Ord_3584_-_Intro_6427ca.pdf` | `2025-04-15_ordinance_EVANS_ORD_INTRO_3584_REGULATING_LIQUOR_LICENSE_FEES_1700ff.pdf` | identical_text |
| `2026-02-09_other_board_Zoning_Board_of_Adjustment_resolutions_ZBA_Resolutions_-_2-9-26_2edc6e.pdf` | `2026-01-12_other_board_Zoning_Board_of_Adjustment_resolutions_ZBA_Resolutions_-_1-12-26_9b55a8.pdf` | identical_text |
| `2026-03-03_report_Public_Safety_-_October_2025_549a30.pdf` | `2025-12-02_report_Public_Safety_-_October_2025_942ec1.pdf` | identical_text |
| `2026-09-16_planning_board_Planning_Board_attachment_536-544_Washington_Avenue_-_2026-08-26_Traffic_Comment_59809e.pdf` | `2026-09-02_planning_board_Planning_Board_attachment_536-544_Washinton_Avenue_-_8-26-26_Traffic_Comment_Res_b60cb0.pdf` | identical_text |
| `2026-12-03_ordinance_BOC_Ord_3630_-_Adopt_1a6520.pdf` | `2026-11-23_ordinance_BOC_Ord_3630_-_Intro_376cb6.pdf` | identical_text |
| `2026-12-03_ordinance_BOC_Ord_3631_-_Adopt_ea3120.pdf` | `2026-11-23_ordinance_BOC_Ord_3631_-_Intro_ce35be.pdf` | identical_text |


**A transcript that goes on with another meeting's.** `2013-08-06_minutes_Minutes_5613d8.pdf` p.30–61 are p.27–58 of `2013-04-25_minutes_Minutes_9c748d.pdf` again (88% of the words on average; most of the rest is the presiding member's name, changed, and scanning differences). The file's own part breaks off on p.29: "…to his neglect towards this maintenance and repair. It might also interest him to 7: 47:07 That's it, Mayor. Thank you. DEPUTY MAYOR EVANS: Thank you. Commissioner Evans. COMMISSIONER EVANS: Thank you, Mayor." The certification on p.61 is dated June 5, 2013, before the 2013-08-06 meeting took place. The Board approved this file as the meeting's transcript on October 15, 2013 (p.62). No vote or statement on those pages is counted for 2013-08-06.


### 8.2 File name and document disagree on the ordinance number

| File | Number in file name | Number printed in the document | Page |
|---|---|---|---|
| `2020-07-21_ordinance_Ord_3448_Intro_Ord_3449_Intro_2e3722.pdf` | 3448 | 3449 | p.1 |
| `2023-07-18_ordinance_BOC_Ord_3525_Intro_af11e0.pdf` | 3525 | 3524 | p.1 |


### 8.3 A later document gives a different adoption date than the ordinance's own copy

| Ord. | Date stated | Date(s) in the ordinance's own record | Words | Source |
|---|---|---|---|---|
| 3620 | 2026-08-08 | 2026-08-18 | "ORDINANCE NO. 3620 ADOPTED ON AUGUST 8, 2026" | `2026-12-01_ordinance_BOC_Ord_3629_-_Intro_157a66.pdf` p.1 |


### 8.4 Hearing held on a different date than the introduction copy scheduled

| Ord. | Title | Hearing scheduled at introduction | Adoption date in the record |
|---|---|---|---|
| 3152 | ORDINANCE PROVIDING FOR ACQUISITION OF WATER METERS, IN AND BY THE TOWNSHIP OF NUTLEY, IN… | 2010-11-04 | 2010-11-09 |
| 3178 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2011-09-20 | 2011-10-04 |
| 3229 | AN ORDINANCE TO AMEND AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES… | 2013-03-05 | 2013-03-19 |
| 3230 | AN ORDINANCE TO AMEND AN ORDINANCE ENTITLED "AN ORDINANCE TO FIX THE SALARIES OF CERTAIN… | 2013-03-19 | 2013-04-25 |
| 3282 | AN ORDINANCE To AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2014-06-03 | 2014-06-10 |
| 3286 | AN ORDINANCE TO AMEND CHAPTER 700 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED "ZONING… | 2014-07-01 | 2014-07-15 |
| 3301 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2014-12-02 | 2014-12-16 |
| 3319 | AN ORDINANCE AMENDING CHAPTER 520 (PROPERTY MAINTENANCE) TO PROVIDE FOR THE MAINTENANCE O… | 2015-09-15 | 2015-10-06 |
| 3320 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2015-09-15 | 2015-10-06 |
| 3325 | AN ORDINANCE OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE OF NEW JERSEY AUTHORIZING… | 2015-11-17 | 2015-11-23 |
| 3327 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESS… | 2015-10-27 | 2015-10-16 |
| 3343 | BOND ORDINANCE PROVIDING FOR THE IMPROVEMENT ,OF THE WATER SUPPLY AND DISTRIBUTION SYSTEM… | 2016-08-16 | 2016-09-06 |
| 3344 | BOND ORDINANCE APPROPRIATING $982,500, AND AUTHORIZING THE ISSUANCE OF $933,375 BONDS OR… | 2016-08-16 | 2016-09-06 |
| 3345 | BOND ORDINANCE PROVIDING FOR THE RECONSTRUCTION OF VARIO US ROADWAYS AND SIDEWALKS IN THE… | 2016-08-16 | 2016-09-06 |
| 3361 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2017-08-01 | 2017-08-15 |
| 3363 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2017-08-01 | 2017-08-15 |
| 3364 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2017-08-01 | 2017-10-03 |
| 3365 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2017-08-01 | 2017-10-03 |
| 3366 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2017-08-01 | 2017-10-03 |
| 3367 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2017-08-01 | 2017-10-03 |
| 3394 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2018-08-21 | 2018-09-04 |
| 3399 | AN ORDINANCE TO AMEND ORDINANCE 412 OF THE CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED WATER… | 2018-11-07 | 2018-12-04 |
| 3406 | AN ORDINANCE TO AMEND AN ORDINANCE, CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPT… | 2018-12-18 | 2019-01-15 |
| 3408 | BOND ORDINANCE APPROPRIATING $1,670,000, AND AUTHORIZING THE ISSUANCE OF $1,586,500 BONDS… | 2018-12-18 | 2018-12-20 |
| 3409 | BOND ORDINANCE APPROPRIATING $256,600, AND AUTHORIZING THE ISSUANCE OF $243,750 BONDS OR… | 2018-12-18 | 2018-12-20 |
| 3411 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WI… | 2018-12-18 | 2019-02-19 |
| 3412 | ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A FINANCIAL AGREEMENT WI… | 2018-12-18 | 2019-02-19 |
| 3431 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2019-12-17 | 2020-01-02 |
| 3434 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2019-12-31 | 2020-01-02 |
| 3435 | AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUT… | 2019-12-31 | 2020-01-02 |
| 3441 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2020-06-04 | 2020-06-16 |
| 3444 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2020-08-04 | 2020-08-11 |
| 3452 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESS… | 2020-09-15 | 2020-10-06 |
| 3483 | BOND ORDINANCE PROVIDING FOR THE REPAIR AND RESTORATION OF DAMAGE TO MUNICIPAL PROPERTY D… | 2021-11-04 | 2021-11-30 |
| 3501 | AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY IN THE COUNTY OF ESS… | 2022-10-13 | 2022-11-01 |
| 3502 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2022-10-13 | 2022-11-01 |
| 3507 | AN ORDINANCE TO AMEND AND REVISE CHAPTER 57 "FIRE DEPARTMENT" OF THE NUTLEY TOWNSHIP CODE | 2023-01-17 | 2023-01-03 |
| 3517 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2023-07-06 | 2023-07-18 |
| 3568 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2024-11-19 | 2024-11-21 |
| 3569 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2024-11-19 | 2024-11-21 |
| 3602 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2025-01-06 | 2026-01-06 |
| 3603 | AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTE… | 2025-01-06 | 2026-01-06 |


### 8.5 Two sources disagree on a member's vote

Where a transcript and the signed vote form disagree, the ledger keeps the signed form and the transcript's reading is listed here; where two copies of a signed form disagree, neither is entered. 'transcript=ABSENT' means the transcript shows the member out of the room for that vote (for example, another member answering the call with 'He stepped out'). The Clerk's published notice of an ordinance's adoption also prints the roll call: where it differs from the transcript, the transcript's vote stands and the notice's is listed.

| Date | Measure | Member | What each source shows | Source |
|---|---|---|---|---|
| 2010-11-09 | RES 247A-10 | COCCHIOLA | minutes_summary=AYE certified=ABSENT | `2010-11-09_minutes_Minutes_3edf67.pdf` p.1 |
| 2010-11-09 | RES 247A-10 | PETRACCO | minutes_summary=AYE certified=ABSENT | `2010-11-09_minutes_Minutes_3edf67.pdf` p.1 |
| 2011-01-04 | ORD 3156 | TUCCI | The Clerk's adoption notice prints: Commissioner Tucci "AYE; the transcript has ABSENT (2011-01-04_minutes_Minutes_b951ed.pdf p.26). | `2011-01-04_minutes_Minutes_b951ed.pdf` p.71 |
| 2011-01-04 | ORD 3157 | TUCCI | The Clerk's adoption notice prints: Commissioner Tucci "AYE; the transcript has ABSENT (2011-01-04_minutes_Minutes_b951ed.pdf p.28). | `2011-01-04_minutes_Minutes_b951ed.pdf` p.73 |
| 2011-10-18 | RES 218-11 | COCCHIOLA | minutes_summary=AYE certified=ABSTAIN | `2011-10-18_minutes_Minutes_0397e9.pdf` p.7 |
| 2012-10-02 | ORD 3220 | PETRACCO | The Clerk's adoption notice prints: Mayor Petracco "ABSENT/EXCUSED"; the transcript has AYE (2012-10-02_minutes_Minutes_055a11.pdf p.16). | `2012-10-02_minutes_Minutes_055a11.pdf` p.60 |
| 2012-10-02 | ORD 3220 | TUCCI | The Clerk's adoption notice prints: Commissioner Tucci "AYE"; the transcript has ABSENT (2012-10-02_minutes_Minutes_055a11.pdf p.15). | `2012-10-02_minutes_Minutes_055a11.pdf` p.60 |
| 2012-12-04 | RES 314-12 | PETRACCO | transcript=AYE certified=ABSTAIN | `2012-12-04_minutes_Minutes_38a8b3.pdf` p.20 |
| 2013-02-05 | RES 46-13 | ROGERS | transcript=AYE certified=NAY | `2013-02-05_minutes_Minutes_218f32.pdf` p.22 |
| 2013-04-25 | ORD 3230 | TUCCI | The Clerk's adoption notice prints: Commissioner Tucci "Absent/Excused"; the transcript has AYE (2013-04-25_minutes_Minutes_9c748d.pdf p.20). | `2013-04-25_minutes_Minutes_9c748d.pdf` p.167 |
| 2013-07-02 | RES 170-13 | PETRACCO | transcript=ABSTAIN certified=AYE | `2013-07-02_minutes_Minutes_118e3b.pdf` p.21 |
| 2014-02-04 | RES 36-14 | SCARPELLI | transcript=ABSENT certified=AYE | `2014-02-04_minutes_Minutes_a0a319.pdf` p.20 |
| 2014-04-01 | RES 73-14 | PETRACCO | transcript=AYE certified=ABSENT | `2014-04-01_minutes_Minutes_115d51.pdf` p.11 |
| 2015-10-06 | RES 291-15 | PETRACCO | transcript=ABSTAIN certified=ABSENT | `2015-10-06_minutes_Minutes_d32387.pdf` p.111 |
| 2015-11-05 | RES 317-15 | TUCCI | transcript=AYE certified=ABSENT | `2015-11-05_minutes_Minutes_a17076.pdf` p.8 |
| 2016-05-17 | RES 129-16 | SCARPELLI | transcript=AYE certified=ABSTAIN | `2016-05-17_minutes_Minutes_22cd74.pdf` p.29 |
| 2021-04-06 | RES 77-21 | EVANS | transcript=ABSENT certified=AYE | `2021-04-06_minutes_BOC_Minutes_-_4-6-21_1c5978.pdf` p.46 |
| 2021-04-20 | RES 106-21 | PETRACCO | transcript=ABSENT certified=AYE | `2021-04-20_minutes_BOC_Minutes_-_4-20-21_23bec0.pdf` p.54 |
| 2022-05-17 | RES 141-22 | SCARPELLI | transcript=ABSTAIN certified=AYE | `2022-05-17_minutes_BOC_Minutes_-_5-17-22_75ebb2.pdf` p.6 |
| 2022-08-16 | RES 223-22 | TUCCI | transcript=ABSENT certified=AYE | `2022-08-16_minutes_BOC_Minutes_-_8-16-22_47587e.pdf` p.127 |
| 2022-08-16 | RES 221-22 | PETRACCO | transcript=ABSENT certified=AYE | `2022-08-16_minutes_BOC_Minutes_-_8-16-22_47587e.pdf` p.128 |
| 2022-08-16 | RES 221-22 | TUCCI | transcript=not called (said to have stepped out on p.127 and not heard voting since) certified=AYE | `2022-08-16_minutes_BOC_Minutes_-_8-16-22_47587e.pdf` p.128 |
| 2022-08-16 | RES 225-22 | TUCCI | transcript=not called (said to have stepped out on p.127 and not heard voting since) certified=AYE | `2022-08-16_minutes_BOC_Minutes_-_8-16-22_47587e.pdf` p.128 |
| 2025-07-01 | RES 167-25 | SCARPELLI | transcript=ABSENT certified=AYE | `2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf` p.127 |
| 2025-07-01 | RES 168-25 | SCARPELLI | transcript=not called (said to have stepped out on p.127 and not heard voting since) certified=AYE | `2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf` p.128 |
| 2025-12-02 | RES 349-25 | TUCCI | transcript=ABSTAIN certified=ABSENT | `2025-12-02_minutes_BOC_Minutes_-_12-2-25_4d9c5b.pdf` p.44 |


A member asking, on the record, to be marked as voting yes (word for word from the transcript):

| Date | Words | The ledger for that member that day | Source |
|---|---|---|---|
| 2020-10-06 | "COMMISSIONER SCARPELLI: Madam Clerk, can you mark me down as yes on Resolution 214-20? THE CLERK: Absolutely." | RES 214-20: AYE (transcript, `2020-10-06_minutes_Minutes_bdeaf2.pdf` p.73) | `2020-10-06_minutes_Minutes_bdeaf2.pdf` p.76 |
| 2025-07-01 | "COMMISSIONER SCARPELLI: Aye. And, Madam Clerk, can you mark me yes on the resolutions I missed, please? Thank you. MADAM CLERK: Yes. Commissioner Petracco." | RES 167-25: transcript=ABSENT certified=AYE; RES 168-25: transcript=not called (said to have stepped out on p.127 and not heard voting since) certified=AYE | `2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf` p.129 |


### 8.6 The annual audits' officials schedules against the Board's own reorganization records

For each audited year, who held each office according to the Board's minutes and resolutions, and who the auditor's "Officials in Office" schedule lists. Where they differ the schedule usually names only one of the year's office-holders, or dates a change to the election rather than the reorganization meeting. Both are quoted; neither is corrected.

| Year | Office | Board's records (from - to) | Audit schedule says |
|---|---|---|---|
| 2016 | Mayor | Alphonse Petracco 2012-05-15 to 2016-05-17 (`2012-05-15_minutes_Minutes_02b658.pdf` p.21); Joseph P. Scarpelli 2016-05-17 to 2020-05-19 (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.1) | Alphonse Petracco: "Mayor, Director of Public Safety" (`undated_financial_2016_Audit_7c8325.pdf` p.80) |
| 2020 | Mayor | Joseph P. Scarpelli 2016-05-17 to 2020-05-19 (`2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf` p.1); Mauro G. Tucci 2020-05-19 to 2022-05-17 (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.1) | Dr. Joseph P. Scarpelli: "Mayor, Director of Public Works" (`undated_financial_2020_Audit_8f0547.pdf` p.90) |
| 2020 | Director of Public Affairs | Steven L. Rogers 2016-05-17 to 2020-05-19 (`2016-05-17_resolution_Resolutions_b9493b.pdf` p.2); John V. Kelly, III 2020-05-19 to 2024-05-21 (`2020-05-19_resolution_Resolutions_975d1e.pdf` p.2) | Steven L. Rogers: "Director of Public Affairs" (`undated_financial_2020_Audit_8f0547.pdf` p.90) |
| 2024 | Mayor | Joseph P. Scarpelli 2022-05-17 to 2024-05-21 (`2022-05-17_resolution_BOC_Resolutions_-_5-17-22_a7f342.pdf` p.1); John V. Kelly, III 2024-05-21 to present (`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1) | John V. Kelly, III: "Mayor, Director of Public Affairs" (`undated_financial_2024_Audit_1ec713.pdf` p.87) |


### 8.7 One court docket number, different parties named

Agendas, resolutions and minutes that cite the same Superior Court docket number but name a different first party in its caption. One of the captions is likely a clerical error; the records do not say which. Spelling variants of one name count as one person.

| Docket | First party named | Dates | Pages | Where (first three) |
|---|---|---|---|---|
| ESX-L-002816-23 | Malik Saqib | 2023-08-15 to 2026-12-15 | 12 | `2023-08-15_agenda_BOC_Agenda_-_8-15-23_7f15a2.pdf` p.3; `2023-08-15_minutes_BOC_Minutes_-_8-15-23_7facaf.pdf` p.22; `2023-08-15_resolution_BOC_Resolutions_-_8-15-23_65a22c.pdf` p.2 … |
| ESX-L-002816-23 | PB Nutclif Master, LLC | 2025-01-07 | 3 | `2025-01-07_agenda_BOC_Agenda_-_1-7-25_6a8833.pdf` p.4; `2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.50; `2025-01-07_resolution_BOC_Resolutions_-_1-7-25_33e1f6.pdf` p.12 |


### 8.8 The Township's website and its own records give different years of service

| Person | A biography on the website says | The website's roster prints | The minutes say |
|---|---|---|---|
| Peter C. Scarpelli | "Peter C. Scarpelli, a former Mayor of Nutley, had over 39 years of service" (`undated_township_page_commissioner-dr-joseph-p-scarpelli.html` p.1) | "1983-2008" (`undated_township_page_board-of-commissioners-1912-to-present.html` p.1) | "Commissioner and former Mayor Pete Scarpelli, with almost 25 years of service" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.2) |


The roster prints one period per person, so it would not show any earlier service by the same person.


### 8.9 Slips in the Clerk's published notices

Of the **429** entries in the notices posted since 2021 (an ordinance or a contract each), **21** print a number, day or amount that the record they announce does not, or dates that cannot be right. A notice is what the public reads; the resolution or ordinance itself is what the Board acted on.

| Meeting | Measure | Notice of | What it prints | Notice |
|---|---|---|---|---|
| 2022-01-18 | Ordinance 3486 | introduced | The notice prints March 25, 2021, before the meeting, as the day it ran. | `undated_public_notice_2022_Public_Notices_Ordinance_3486_2022_TUCCI_BOC_ORDINANCE_INTRO_3486_FRANKLIN__d9a05a.pdf` p.1 |
| 2022-01-18 | RES 18-22 | contract | The notice prints a term from October 21, 2022 through October 20, 2022, which ends before it begins. | `undated_public_notice_2022_Public_Notices_Township_Forester_Oct_2021-2022_2022_Award_of_Contract_Fair__6e0fe8.pdf` p.1 |
| 2022-02-01 | Ordinance 3485 | adopted | The notice prints February 10, 2021, before the meeting, as the day it ran. | `undated_public_notice_2022_Public_Notices_2022_BOC_NON_-UNION_Salary_Adption_3485_cc616d.pdf` p.1 |
| 2022-06-07 | RES 155-22 | contract | The notice prints Resolution No. 15-22; the resolution of that day naming the firm is No. 155-22. | `undated_public_notice_2022_Public_Notices_New_Fencing_and_Scoreboard_2022_Award_Contract_F_O_The_LandT_2fed31.pdf` p.1 |
| 2022-08-16 | Ordinance 3497 | adopted | The notice prints Ordinance No. 3498; the title it prints is Ordinance 3497's. | `undated_public_notice_2022_Public_Notices_Ordinance_3497_2022_BOC_ORDINANCE_ADOPTION_3497_Ordinance_Ad_1c3792.pdf` p.1 |
| 2022-08-16 | RES 223-22 | contract | The notice prints $614,652.50; the resolution prints $311,643.01, $203,000.00, $103,223.29, $5,419.72 (2022-08-16_resolution_BOC_Resolutions_-_8-16-22_eb218f.pdf p.9). | `undated_public_notice_2022_Public_Notices_King_Street_Roadway_Improvement_Project_Belleville_Border_Un_33c973.pdf` p.1 |
| 2022-11-01 | RES 314-22 | agreement | The notice prints Resolution No. 341-21; the resolution of that day naming the firm is No. 314-22. | `undated_public_notice_2022_Public_Notices_Cambridge_Heights_at_Nutley_Umbrella_Association_Inc._2022_M_d4cd7f.pdf` p.1 |
| 2023-04-04 | RES 92-23 | contract | The notice prints Resolution No. 93-23; the resolution of that day naming the firm is No. 92-23. The notice prints $15,600.00; the resolution prints $17,500.00, $1,980.00, $23,760.00 (2023-04-04_resolution_BOC_Resolutions_-_4-4-23_42c99a.pdf p.16). | `undated_public_notice_2023_Public_Notices_2023_Tucci_Reso_92-23_Monmouth_Telecom_042e9b.pdf` p.1 |
| 2024-08-20 | RES 214-24 | change order | The notice prints July 2, 2024, before the meeting, as the day it ran. | `undated_public_notice_2024_Public_Notices_Change_Order_No._1_2024_OToole_Scrivo_Change_Order_No._1_Leg_fa8091.pdf` p.1 |
| 2024-08-20 | RES 215-24 | change order | The notice prints July 2, 2024, before the meeting, as the day it ran. | `undated_public_notice_2024_Public_Notices_Change_Order_No._1_2024_Banker_Group_Change_Order_No._1_Fina_7d9a5d.pdf` p.1 |
| 2024-08-20 | RES 225-24 | contract | The notice prints July 11, 2024, before the meeting, as the day it ran. | `undated_public_notice_2024_Public_Notices_Review_and_Preparation_of_the_Fiscal_and_Financial_Impacts_o_dc7b9f.pdf` p.1 |
| 2024-08-20 | RES 228-24 | contract | The notice prints July 11, 2024, before the meeting, as the day it ran. | `undated_public_notice_2024_Public_Notices_Dental_Plan_Services_2024_Delta_Dental_Contract_Award_Reso_2_fee3cb.pdf` p.1 |
| 2024-09-17 | RES 244-24 | change order | The notice prints $4,000.00; the resolution prints $4,400.00 (2024-09-17_resolution_BOC_Resolutions_-_9-17-24_e8b047.pdf p.4). | `undated_public_notice_2024_Public_Notices_Change_Order_No._1_2024_The_Shade_Tree_Dept_Change_Order_No._8607b1.pdf` p.1 |
| 2025-03-04 | RES 69-25 | contract | The notice prints March 5, 2025; the Board met on March 4, 2025. | `undated_public_notice_2025_Public_Notices_Specialized_Accounting_Services_to_Assist_the_Chief_Financia_2c993c.pdf` p.1 |
| 2026-05-05 | RES 117-26 | contract | The notice prints $6,000.00; the resolution prints $17,500.00 (2026-05-05_resolution_BOC_Resolutions_-_5-5-26_6fb293.pdf p.15). | `undated_public_notice_Public_Notices_Contracts_Awarded_and_Extended_and_Change_Orders_-_May_5_2026_Mee_e88d9d.pdf` p.1 |
| 2026-10-20 | Ordinance 3626 | adopted | The day it ran is printed as "Wednesday 21, 2026". | `undated_public_notice_Public_Notices_Ordinance_3626_Adoption_cedf17.pdf` p.1 |
| 2026-11-05 | Ordinance 3627 | introduced | The notice prints November 6, 2026; the Board met on November 5, 2026. | `undated_public_notice_Public_Notices_Ordinance_3627_Introduction_Ord_3627_Intro_1a7402.pdf` p.1 |
| 2026-11-05 | Ordinance 3628 | introduced | The notice prints November 6, 2026; the Board met on November 5, 2026. | `undated_public_notice_Public_Notices_Ordinance_3628_Introduction_Ord_3628_Intro_04067d.pdf` p.1 |
| 2026-11-05 | RES 296-26 | contract | The notice prints $1,000.00; the resolution prints $2,500.00 (2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf p.4). | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.1 |
| 2026-11-05 | RES 328-26 | contract | The notice prints a term from January 1, 2027 through December 31, 2026, which ends before it begins. | `undated_public_notice_Public_Notices_Contracts_Awarded_-_November_5_2026_Meeting_Contracts_Awarded_-_1_038033.pdf` p.3 |
| 2026-12-01 | RES 351-26 | contract | The notice prints a term from November 1, 2026 through October 31, 2026, which ends before it begins. | `undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf` p.1 |



## 9. Records not online (what an OPRA request would need to ask for)

- The online record starts **2008-01-02**. Nothing earlier is posted on either Township site.
- Held meetings with **no minutes online: 58**. For those dates, whatever else is online is listed; `votes` counts any votes read from signed vote forms posted with the resolutions or printed in the Clerk's adoption notices. The last column gives the later agenda that lists the meeting's minutes for the Board's approval (its MINUTES heading), where one does: those minutes were written, but are not posted.

| Date | Meeting | Online for that date | Votes from forms and notices | Minutes listed for approval on |
|---|---|---|---|---|
| 2008-04-01 | Tuesday, April 1 | agenda | 0 | 2008-05-06 agenda (`2008-05-06_agenda_Agenda_67228a.pdf` p.1) |
| 2008-10-21 | Tuesday, October 21 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2008-11-03 | Monday, November 3 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2008-11-18 | Tuesday, November 18 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2008-12-02 | Tuesday, December 2 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2008-12-16 | Tuesday, December 16 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2008-12-31 | Wednesday, December 31 | agenda | 0 | 2009-06-09 agenda (`2009-06-09_agenda_Agenda_4d0318.pdf` p.1) |
| 2009-09-15 | Tuesday, September 15 | agenda | 0 | 2009-10-06 agenda (`2009-10-06_agenda_Agenda_254309.pdf` p.1) |
| 2015-03-13 | Friday, March 13 - Budget Workshop | agenda | 0 |  |
| 2016-01-22 | Board of Commissioners - Emergency Meeting,Friday, January… | agenda, attachment | 0 |  |
| 2016-03-23 | Board of Commissioners Budget Workshop Meeting,Wednesday, M… | agenda | 0 |  |
| 2018-12-31 | Monday, December 31 9:00 AM | agenda | 0 |  |
| 2020-01-14 | Tuesday, January 14 7:00 PM | agenda, bill_list, report, resolution | 60 |  |
| 2021-03-10 | Board of Commissioners Budget Workshop Meeting | agenda | 0 |  |
| 2022-03-23 | Board of Commissioners Budget Workshop Meeting | agenda | 0 |  |
| 2022-07-19 | Board of Commissioners Meeting | agenda, attachment, bill_list, ordinance, report, resolution | 40 | 2022-08-16 agenda (`2022-08-16_agenda_BOC_Agenda_-_8-16-22_5f2f9b.pdf` p.1) |
| 2022-12-06 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 160 | 2023-01-03 agenda (`2023-01-03_agenda_BOC_Agenda_-_1-3-23_f3dc04.pdf` p.1) |
| 2023-02-21 | Board of Commissioners Meeting | agenda, ordinance, resolution | 65 | 2023-03-21 agenda (`2023-03-21_agenda_BOC_Agenda_-_3-21-23_5fa4e8.pdf` p.1) |
| 2024-04-02 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 70 | 2024-05-07 agenda (`2024-05-07_agenda_BOC_Agenda_-_5-7-24_18d821.pdf` p.1) |
| 2024-04-16 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 0 | 2024-05-07 agenda (`2024-05-07_agenda_BOC_Agenda_-_5-7-24_18d821.pdf` p.1) |
| 2024-05-07 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 65 | 2024-06-06 agenda (`2024-06-06_agenda_BOC_Agenda_-_6-6-24_733fc5.pdf` p.1) |
| 2024-06-06 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 80 | 2024-07-02 agenda (`2024-07-02_agenda_BOC_Agenda_-_7-2-14_14669b.pdf` p.1) |
| 2024-06-18 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 75 | 2024-07-16 agenda (`2024-07-16_agenda_BOC_Agenda_-_7-16-14_9a9181.pdf` p.1) |
| 2024-07-02 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 55 | 2024-08-06 agenda (`2024-08-06_agenda_BOC_Agenda_-_8-6-24_c33155.pdf` p.1) |
| 2024-07-16 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 30 | 2024-10-01 agenda (`2024-10-01_agenda_BOC_Agenda_-_10-1-24_9933d8.pdf` p.1) |
| 2024-08-06 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 95 | 2024-10-01 agenda (`2024-10-01_agenda_BOC_Agenda_-_10-1-24_9933d8.pdf` p.1) |
| 2024-08-20 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 5 | 2024-10-01 agenda (`2024-10-01_agenda_BOC_Agenda_-_10-1-24_9933d8.pdf` p.1) |
| 2024-09-03 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 5 | 2024-10-01 agenda (`2024-10-01_agenda_BOC_Agenda_-_10-1-24_9933d8.pdf` p.1) |
| 2024-09-17 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 110 | 2024-10-15 agenda (`2024-10-15_agenda_BOC_Agenda_-_10-15-24_b9fa1c.pdf` p.1) |
| 2024-09-20 | Board of Commissioners Meeting (Continued from 9/17/24) | nothing | 10 | 2024-10-15 agenda (`2024-10-15_agenda_BOC_Agenda_-_10-15-24_b9fa1c.pdf` p.1) |
| 2024-11-07 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 0 | 2024-12-17 agenda (`2024-12-17_agenda_BOC_Agenda_-_12-17-24_5bbf0c.pdf` p.1) |
| 2024-11-21 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 110 | 2024-12-17 agenda (`2024-12-17_agenda_BOC_Agenda_-_12-17-24_5bbf0c.pdf` p.1) |
| 2024-12-03 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 80 | 2025-01-07 agenda (`2025-01-07_agenda_BOC_Agenda_-_1-7-25_6a8833.pdf` p.1) |
| 2024-12-17 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 120 | 2025-01-21 agenda (`2025-01-21_agenda_BOC_Agenda_-_1-21-25_f674a3.pdf` p.1) |
| 2025-03-18 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, resolution | 5 | 2025-04-15 agenda (`2025-04-15_agenda_04.15.25_AGENDA_8b44e8.pdf` p.1) |
| 2025-08-19 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 5 | 2025-10-07 agenda (`2025-10-07_agenda_BOC_Agenda_-_10-7-25_d42c81.pdf` p.1) |
| 2025-09-02 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 0 | 2025-10-07 agenda (`2025-10-07_agenda_BOC_Agenda_-_10-7-25_d42c81.pdf` p.1) |
| 2025-09-03 | Board of Commissioners Meeting (Continued from 9/2) | nothing | 0 | 2025-10-07 agenda (`2025-10-07_agenda_BOC_Agenda_-_10-7-25_d42c81.pdf` p.1) |
| 2025-12-31 | Board of Commissioners Meeting | agenda, ordinance, resolution | 15 | 2026-02-03 agenda (`2026-02-03_agenda_BOC_Agenda_-_2-3-26_a75c9d.pdf` p.1) |
| 2026-03-03 | Board of Commissioners Meeting and Continued Meeting of Mar… | agenda, bill_list, ordinance, report, resolution | 0 | 2026-04-07 agenda (`2026-04-07_agenda_BOC_Agenda_-_4-7-26_2c7c9a.pdf` p.1) |
| 2026-03-05 | Board of Commissioners Meeting (continued from March 3, 202… | nothing | 0 | 2026-04-07 agenda (`2026-04-07_agenda_BOC_Agenda_-_4-7-26_2c7c9a.pdf` p.1) |
| 2026-03-10 | Board of Commissioners Budget Workshop Meeting | agenda | 0 | 2026-04-07 agenda (`2026-04-07_agenda_BOC_Agenda_-_4-7-26_2c7c9a.pdf` p.1) |
| 2026-04-07 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 85 | 2026-05-19 agenda (`2026-05-19_agenda_BOC_Agenda_-_5-19-26_a6d175.pdf` p.1) |
| 2026-04-20 | Board of Commissioners Meeting (Continued Meeting of 4/7) | nothing | 0 | 2026-07-07 agenda (`2026-07-07_agenda_BOC_Agenda_-_7-7-26_f44c4c.pdf` p.1) |
| 2026-04-21 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 70 | 2026-07-07 agenda (`2026-07-07_agenda_BOC_Agenda_-_7-7-26_f44c4c.pdf` p.1) |
| 2026-05-05 | Board of Commissioners Meeting | agenda, bill_list, ordinance, resolution | 85 | 2026-07-07 agenda (`2026-07-07_agenda_BOC_Agenda_-_7-7-26_f44c4c.pdf` p.1) |
| 2026-05-19 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 80 | 2026-07-07 agenda (`2026-07-07_agenda_BOC_Agenda_-_7-7-26_f44c4c.pdf` p.1) |
| 2026-06-04 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report, resolution | 65 | 2026-07-07 agenda (`2026-07-07_agenda_BOC_Agenda_-_7-7-26_f44c4c.pdf` p.1) |
| 2026-07-21 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 45 | 2026-09-15 agenda (`2026-09-15_agenda_BOC_Agenda_-_9-15-26_d2f8dc.pdf` p.1) |
| 2026-08-04 | Board of Commissioners Meeting | agenda, bill_list, ordinance, resolution | 5 | 2026-09-01 agenda (`2026-09-01_agenda_BOC_Agenda_-_9-1-26_6de3e0.pdf` p.1) |
| 2026-08-18 | Board of Commissioners Meeting | agenda, bill_list, ordinance, report, resolution | 45 | 2026-09-15 agenda (`2026-09-15_agenda_BOC_Agenda_-_9-15-26_d2f8dc.pdf` p.1) |
| 2026-09-01 | Board of Commissioners Meeting | agenda, bill_list, ordinance, resolution | 10 | 2026-10-20 agenda (`2026-10-20_agenda_BOC_Agenda_-_10-20-26_7f348a.pdf` p.1) |
| 2026-09-15 | Board of Commissioners Meeting | agenda, resolution | 130 | 2026-10-20 agenda (`2026-10-20_agenda_BOC_Agenda_-_10-20-26_7f348a.pdf` p.1) |
| 2026-11-05 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, resolution | 0 | 2026-12-15 agenda (`2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.1) |
| 2026-11-23 | Board of Commissioners Special Meeting | ordinance | 0 | 2026-12-15 agenda (`2026-12-15_agenda_BOC_Agenda_-_12-15-26_072e29.pdf` p.1) |
| 2026-12-01 | Board of Commissioners Meeting | agenda, bill_list, ordinance, proclamation, report | 10 |  |
| 2026-12-03 | Board of Commissioners Special Meeting (via Zoom) | nothing | 0 |  |
| 2026-12-15 | Board of Commissioners Meeting | agenda | 15 |  |


- **The 2013-08-06 transcript is online only in part.** From p.30 on, the posted file is the 2013-04-25 transcript again (section 8.1), so what was said and voted that night after p.29 is not online.

- Meetings **missing from the Township's meeting calendar** whose minutes a later agenda lists for approval, with no minutes online: **9**. The agenda's line is quoted as printed.

| Meeting | The agenda's line | Listed on |
|---|---|---|
| 2008-04-15 | April 15, 2008/Public Hearing & Adoption 2008 Municipal Budget | 2008-06-02 agenda, `2008-06-02_agenda_Agenda_747d1a.pdf` p.1 |
| 2008-12-08 | December 8, 2008(Continued Meeting) | 2009-06-09 agenda, `2009-06-09_agenda_Agenda_4d0318.pdf` p.1 |
| 2011-12-28 | December 20, 2011 & Continued Meeting December 28, 2011 | 2012-04-03 agenda, `2012-04-03_agenda_Agenda_a6c7ae.pdf` p.1 |
| 2021-01-06 | January 6, 2021 | 2021-02-16 agenda, `2021-02-16_agenda_BOC_Agenda_-_2-16-21_812335.pdf` p.1 |
| 2023-03-22 | March 22, 2023 Budget Workshop | 2023-04-18 agenda, `2023-04-18_agenda_BOC_Agenda_-_4-18-23_2f33b2.pdf` p.1 |
| 2024-05-10 | May 10, 2024 (Budget Workshop) | 2024-06-06 agenda, `2024-06-06_agenda_BOC_Agenda_-_6-6-24_733fc5.pdf` p.1 |
| 2024-06-26 | June 26, 2024 Continued Meeting | 2024-08-20 agenda, `2024-08-20_agenda_BOC_Agenda_-_8-20-24_49ba25.pdf` p.1 |
| 2024-11-08 | November 7, 2024 (continued on November 8, 2024) | 2024-12-17 agenda, `2024-12-17_agenda_BOC_Agenda_-_12-17-24_5bbf0c.pdf` p.1 |
| 2025-03-05 | March 5, 2025 Budget Workshop | 2025-06-03 agenda, `2025-06-03_agenda_BOC_Agenda_-_6-3-25_7cf514.pdf` p.1 |


- Board meetings **announced by Sunshine notice** on the Township's News page but missing from its meeting calendar: **7**. 4 of the notices say a quorum of the Board "may be present" at another body's meeting or an event; the rest announce a meeting the Board holds. Each notice is quoted as posted; the last column gives the later agenda that lists the meeting's minutes for approval, where one does.

| Meeting | The notice | Notice file (published) | Minutes listed for approval on |
|---|---|---|---|
| 2019-11-06 | PLEASE TAKE NOTICE, in accordance with the Open Public Meeting Law, Chapter 231, P.L. 1975, advanced notice is given that the Governing Body of the Township of Nutley may be present for a Community Meeting; and PLEASE TAKE NOTICE, that the Community Meeting is presented by Topology, a Professional Planning Service related to the Redevelopment of Hoffman LaRoche; and PLEASE TAKE NOTICE, that the Community Meeting wil… | `2019-10-29_news_7256.html` (2019-10-29) | none found |
| 2022-04-27 | PLEASE TAKE NOTICE, a quorum of the Governing Body may be present at the regular scheduled Planning Board meeting of Wednesday, April 27, 2022 at 7:00 P.M; and PLEASE TAKE NOTICE, a quorum of the Zoning Board of Adjustment may be present at the regular scheduled Planning Board meeting of Wednesday, April 27, 2022 at 7:00 P.M; and PLEASE TAKE NOTICE, a quorum of the Board of Education may be present at the regular sc… | `2022-02-22_news_14426.html` (2022-02-22) | none found |
| 2024-01-22 | PLEASE TAKE NOTICE, a quorum of the Governing Body and the Board of Education may be present on Monday, January 22, 2024 at 6:30 P.M; and PLEASE TAKE NOTICE a joint meeting of the Governing Body and the Board of Education has been planned for the purpose of a ceremonial signing of the Shared Use Agreement (Resolution No. 138-23), regarding community use of the Nutley Township Board of Education Facilities, followed… | `2024-01-11_news_18593.html` (2024-01-11) | none found |
| 2024-05-10 | PLEASE TAKE NOTICE, the Township of Nutley Board of Commissioners will hold a Budget Workshop Meeting on Friday, May 10, 2024 at 9:30 A.M; and PLEASE TAKE FURTHER NOTICE, that the Budget Workshop Meeting will be held at One Kennedy Drive, Town Hall, 3rd Floor Commission Chambers; and PLEASE TAKE FURTHER NOTICE, that formal action may be taken. | `2024-05-09_news_19276.html` (2024-05-09) | 2024-06-06 agenda (`2024-06-06_agenda_BOC_Agenda_-_6-6-24_733fc5.pdf` p.1) |
| 2024-12-10 | PLEASE TAKE NOTICE, the Board of Commissioners will hold a special executive session meeting in accordance with N.J.S.A 10:4-11, on Tuesday, December 10, 2024 at 11:00 A.M.; and PLEASE TAKE NOTICE, that the purpose of this special executive session meeting is to discuss contract negotiations; and PLEASE TAKE NOTICE, that no formal action will be taken. PLEASE TAKE FURTHER NOTICE, the meeting will be held at the Town… | `2024-11-25_news_20363.html` (2024-11-25) | none found |
| 2025-02-19 | PLEASE TAKE NOTICE, a quorum of the Governing Body may be present at the regular scheduled Planning Board meeting of Wednesday, February 19, 2025 at 7:00 P.M.; and PLEASE TAKE NOTICE, a quorum of the Zoning Board of Adjustment may be present at the regular scheduled Planning Board meeting of Wednesday, February 19, 2025 at 7:00 P.M.; and PLEASE TAKE NOTICE, a quorum of the Board of Education may be present at the re… | `2025-01-29_news_20676.html` (2025-01-29) | none found |
| 2025-03-05 | PLEASE TAKE NOTIC E, the Township of Nutley Board of Commissioners will hold a Budget Workshop Meeting on Wednesday, March 5, 2025 at 10:00AM; and PLEASE TAKE FURTHER NOTICE, that the Budget Workshop Meeting will be held at One Kennedy Drive, Town Hall, 3rd Floor Commission Chambers; and PLEASE TAKE FURTHER NOTICE , that formal action may be taken. | `2025-02-24_news_20778.html` (2025-02-24) | 2025-06-03 agenda (`2025-06-03_agenda_BOC_Agenda_-_6-3-25_7cf514.pdf` p.1) |


- The MINUTES lists of agendas also name **58** sets of executive (closed) session minutes, of meetings from 2012-01-20 to 2016-10-04; later agendas list them under their own EXECUTIVE MINUTES heading. None is posted.
- Dates printed in an agenda's minutes list that fall after the agenda itself, so cannot be read as given (not used): "Board of Commissioners/September 4, 4007" (2008-02-19 agenda, `2008-02-19_agenda_Agenda_849907.pdf` p.1); "July 1, 2008 September 19, 2009 (Continued Meeting)" (2009-06-09 agenda, `2009-06-09_agenda_Agenda_4d0318.pdf` p.1).

- Regular (Tuesday) meetings since 2016-01-05 with **no bill list online: 5** (2019-12-31, 2023-02-21, 2025-04-15, 2026-09-15, 2026-12-15). The Board approves the bills at each regular meeting.

- Vote forms posted **before the vote was filled in**, by year (a form posted in two files counts twice): 2011: 3, 2012: 4, 2013: 2, 2014: 1, 2015: 2, 2017: 14, 2018: 1, 2019: 2, 2020: 76, 2021: 49, 2022: 123, 2023: 99, 2024: 174, 2025: 201, 2026: 134.
- Filled-in vote forms with **no mark for one member**: RES 21-16 of 2016-01-19, Petracco (`2016-01-19_minutes_Minutes_0a2960.pdf` p.85); RES 29-17 of 2017-01-17, Scarpelli (`2017-01-17_resolution_Resolutions_d1c185.pdf` p.35); RES 51-20 of 2020-02-18, Scarpelli (`2020-02-18_resolution_Resolutions_6df670.pdf` p.12).
  Of these, 8 were filled in for one member only and posted unsigned, so they show how no one voted:

| Meeting | Measure | What the form holds | Source |
|---|---|---|---|
| 2013-01-03 | RES 6-13 | SCARPELLI: in the row Absent/Excused | `2013-01-03_minutes_Minutes_2fe1b1.pdf` p.41 |
| 2024-05-21 | RES 116-24 | KELLY: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.1 |
| 2024-05-21 | RES 117-24 | EVANS: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.2 |
| 2024-05-21 | RES 118-24 | TUCCI: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.3 |
| 2024-05-21 | RES 119-24 | SCARPELLI: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.4 |
| 2024-05-21 | RES 120-24 | PETRACCO: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.5 |
| 2024-05-21 | RES 121-24 | KELLY: 'ABSTAIN' in the row Not Voting | `2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf` p.6 |
| 2025-09-16 | RES 229-25 | KELLY: 'via Zoom teleconference' in the row Yes | `2025-09-16_resolution_BOC_Resolutions_-_9-16-25_54d426.pdf` p.17 |

- Signed vote forms whose **resolution number cannot be read: 17** (by year: 2011: 1, 2012: 10, 2013: 3, 2015: 2, 2023: 1). Their marks are credited to no resolution; the transcript's roll call, where there is one, still counts. Each is in `vote_exceptions` (reason `grid_unassigned`) with its file and page. The forms below show the number line as scanned: blank, "NA", or too damaged to read.

| Date | Form | The number line as scanned |
|---|---|---|
| 2011-06-07 | `2011-06-07_minutes_Minutes_b187b6.pdf` p.196 | by: _ _Conunissioner Thomas J. Evans._ __ _ _ N o. _287-10 |
| 2012-04-03 | `2012-04-03_minutes_Minutes_af7601.pdf` p.157 | co:::='s :.:ii:::o:cne::: r __,Tc.:: u ::: cc :.:___ _ __ _e _e __ No. |
| 2012-04-03 | `2012-04-03_minutes_Minutes_af7601.pdf` p.160 | by: _ _Comm issioner _Mauro G. Tucci _e _ _ _ �_ N o. 308,10_ _e _e |
| 2012-04-03 | `2012-04-03_minutes_Minutes_af7601.pdf` p.162 | by: Commissioner Mauro G. Tucci _ __e _e __ __ __ No._2l7-l l |
| 2012-04-03 | `2012-04-03_minutes_Minutes_af7601.pdf` p.163 | by: _ _Commissioner Mauro G. Tucci _ __ __ _No._ _21- 11 |
| 2012-05-15 | `2012-05-15_minutes_Minutes_072351.pdf` p.99 | by: Commissioner Mauro G. Tucci _ _ _ _ _ _ ____a _ No._218-1 !__a |
| 2012-05-15 | `2012-05-15_minutes_Minutes_072351.pdf` p.100 | by. _ _Commissioner _Mauro G. Tucc._ _ _ _ _ _ __ No. 308-10, |
| 2012-05-15 | `2012-05-15_minutes_Minutes_072351.pdf` p.103 | by: _ _CorTu-nissioner Mauro G. Iucci_ __ __ __ No. _ _21-11 |
| 2013-03-19 | `2013-03-19_minutes_Minutes_6981a6.pdf` p.231 | by Commissioner Alphonse Petracco No. 56-12 |
| 2013-03-19 | `2013-03-19_minutes_Minutes_6981a6.pdf` p.233 | by. _ _Corn.missioner Scarpelli No._ _230-09 |
| 2013-04-25 | `2013-04-25_minutes_Minutes_9c748d.pdf` p.153 | by: _ _Co:m..rn..issior:e1 Scc...r.---peili No _ _230-09 |


- Roll-call entries that could not be read from any posted copy: **249** (listed in the `vote_exceptions` table with file and page).
- Executive (closed) session minutes are not posted; the Board approves them separately (for example 2026-02-03 minutes p.4).

Under N.J.S.A. 47:1A-1.1 the custodian of a municipality's records is the municipal clerk; under 47:1A-5 the custodian must answer "as soon as possible, but not later than seven business days after receiving the request"; under 10:4-14 minutes must be "promptly available to the public" (full text in section 10).


### 9.1 The Board's published meeting schedules against its meeting calendar

Each year the Township publishes the Board's schedule of regular meetings as a public notice. The Open Public Meetings Act requires "a schedule of the regular meetings of the public body to be held during the succeeding year. Such schedule shall contain the location of each meeting to the extent it is known, and the time and date of each meeting. In the event that such schedule is thereafter revised, the public body, within 7 days following such revision, shall post, mail and submit such revision in the manner described above." (N.J.S.A. 10:4-18). Schedules for 2023, 2024, 2026, 2027 are among the notices collected from the Township's website. Each date they list is set against the Township's meeting calendar, and each calendar meeting they leave out is listed with any notice of it on record. A notice not among the files collected may still have been published elsewhere, for example in a newspaper.

| Year | Schedule | Dates read from it | Held, with records online | On the calendar, nothing online | Cancelled on the calendar | Not on the calendar | Still to come | Calendar meetings the schedule does not list |
|---|---|---|---|---|---|---|---|---|
| 2023 | `undated_public_notice_2022_Public_Notices_2023_Board_of_Commissioners_Meeting_Schedule_2023_BOC_Public_038887.pdf` p.1 | 25 | 23 | 0 | 1 | 1 | 0 | 1 |
| 2024 | `undated_public_notice_2024_Public_Notices_2024_Board_of_Commissioners_Public_Meeting_Schedule_2024_BOC_f515ec.pdf` p.1 | 25 | 23 | 0 | 1 | 1 | 0 | 2 |
| 2026 | `undated_public_notice_Public_Notices_2026_Board_of_Commissioners_Meeting_Schedule_2026_BOC_Public_Meet_5dcaa8.pdf` p.1 | 25 | 22 | 0 | 2 | 0 | 1 | 6 |
| 2027 | `undated_public_notice_Public_Notices_2027_Board_of_Commissioners_Meeting_Schedule_2027_BOARD_OF_COMMIS_78a86a.pdf` p.1 | 22 | 0 | 0 | 0 | 0 | 22 | 0 |


Each difference:

| Date | In the schedule | The calendar | Notice of the meeting held instead, or of the meeting not listed |
|---|---|---|---|
|  | the notice says "Friday, December 30, 2023" | that date is a Saturday | `undated_public_notice_2022_Public_Notices_2023_Board_of_Commissioners_Meeting_Schedule_2023_BOC_Public_038887.pdf` p.1 |
|  | the notice says "Wednesday, December 31, 2026" | that date is a Thursday | `undated_public_notice_Public_Notices_2026_Board_of_Commissioners_Meeting_Schedule_2026_BOC_Public_Meet_5dcaa8.pdf` p.1 |
|  | no date can be read near these first or third Tuesdays: 2027-04-20, 2027-10-19, 2027-12-21 | the notice's text layer prints some lines over each other | `undated_public_notice_Public_Notices_2027_Board_of_Commissioners_Meeting_Schedule_2027_BOARD_OF_COMMIS_78a86a.pdf` p.1 |
| 2023-03-21 | listed as "March 21, 20223" (the year as printed) | read as 2023-03-21 |  |
| 2023-07-05 | listed | no meeting on the calendar that day; the calendar has a meeting on 2023-07-06 (Board of Commissioners Meeting) | 2023-07-06: `2023-06-09_news_17385.html` p.1 |
| 2024-09-20 | not listed | Board of Commissioners Meeting (Continued from 9/17/24); posted: nothing | none among the files collected |
| 2024-11-19 | listed | no meeting on the calendar that day; the calendar has a meeting on 2024-11-21 (Board of Commissioners Meeting) | 2024-11-21: none among the files collected |
| 2026-02-18 | not listed | Joint Meeting of the Planning Board, Zoning Board of Adjustment, Boar…; posted: agenda, minutes | `undated_public_notice_Public_Notices_Joint_Meeting_of_the_Planning_Board_Zoning_Board_of_Adjustment_Bo_6bae92.pdf` p.1 |
| 2026-03-05 | not listed | Board of Commissioners Meeting (continued from March 3, 2026) ** Zoom…; posted: nothing | `undated_public_notice_Public_Notices_Continuation_of_March_3_2026_Board_of_Commissioners_Meeting_2026._5fba6e.pdf` p.1 |
| 2026-03-10 | not listed | Board of Commissioners Budget Workshop Meeting; posted: agenda | `undated_public_notice_Public_Notices_Board_of_Commissioners_Budget_Workshop_Meeting_-_March_10_2026_20_c406a2.pdf` p.1 |
| 2026-04-20 | not listed | Board of Commissioners Meeting (Continued Meeting of 4/7); posted: nothing | `undated_public_notice_Public_Notices_Continuation_of_April_7_2026_Board_of_Commissioners_Meeting_april_3de570.pdf` p.1 |
| 2026-11-23 | not listed | Board of Commissioners Special Meeting; posted: ordinance | `2026-11-20_news_23542.html` p.1 |
| 2026-12-03 | not listed | Board of Commissioners Special Meeting (via Zoom); posted: nothing | `2026-11-23_news_23555.html` p.1 |



### 9.2 The Township's public notices

The Township's website posts its legal notices on its Public Notices pages, one per year from 2016, and its redevelopment plans on its Roche page. **408** of these files are on record (3 more were copies of a file already on record and 1 could not be downloaded). The site gives them no dates; where a date is needed it comes from the notice's own text.

| Kind | Files |
|---|---|
| Ordinances (introduction and adoption) | 152 |
| Contract awards, extensions and agreements | 124 |
| Other boards' meeting schedules and notices | 33 |
| Change orders | 32 |
| Planning or Zoning Board decisions (notices of action) | 22 |
| Other | 16 |
| Board of Commissioners meeting schedules and Sunshine notices | 12 |
| Bids, RFQs and auctions | 8 |
| Budget and audit | 4 |
| Elections | 4 |
| Redevelopment plans | 1 |


The ordinance notices name **100** ordinance numbers; every one is in the ordinance ledger.

The notices of contract awards, change orders and bids name **116** resolutions; 116 have a vote or an agenda line on record.


Read entry by entry, the notices give **210** introductions and adoptions of ordinances (59 of them copies bound in the 2011–2014 minutes; `reports/ordinance_notices.csv`) and **278** contracts, extensions, agreements and change orders (`reports/contract_notices.csv`), by the year of the meeting:

| Kind | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| contract | 12 | 33 | 3 | 10 | 55 | 80 |
| change order | 2 | 9 |  | 5 | 9 | 15 |
| extension |  |  |  |  | 5 | 17 |
| agreement |  | 3 |  |  | 5 | 5 |
| resolution | 1 | 5 |  |  | 1 | 1 |
| sale |  |  |  |  |  | 1 |
| amendment |  |  |  |  |  | 1 |


The count follows what is posted, not what was awarded: of 2021, 2023, 2024 fewer than 20 are on the page.


## 10. New Jersey law that governs the Board (verbatim)

Text is quoted from the statute corpus stored in the database; each heading gives the section and the corpus version. A quote marked … is an excerpt.

### Form of government: the Walsh Act (commission form)

**N.J.S.A. 40:70-1. Short title** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> Chapters 70 to 76 of this title (s. 40:70-1 et seq.), shall be known as the "commission form of government law" .

**N.J.S.A. 40:72-1. Commissioners; number** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The commission shall consist of three members in municipalities having less than twelve thousand inhabitants; and of five members in municipalities having twelve thousand inhabitants or more, subject to the provisions of sections 40:72-1.1 to 40:72-1.3 of this Title. Amended by L.1948, c. 21, p. 82, s. 2; L.1953, c. 365, p. 1948, s. 1, eff. Aug. 11, 1953; L.1980, c. 94, s. 4, eff. Jan. 1, 1981.

**N.J.S.A. 40:72-2. All powers vested in board of commissioners** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The board of commissioners established hereunder shall have all the executive, administrative, judicial and legislative powers and duties heretofore had and exercised by the mayor and city council and all other executive or legislative bodies in such municipality, and shall have complete control over the affairs of such municipality.

**N.J.S.A. 40:72-4. Department; distribution of powers** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The executive, administrative, judicial and legislative powers, authority and duties in such municipality shall be distributed into and among five departments, except that in municipalities having but three commissioners, three departments shall be designated and provided by the consolidation of the first and third departments and the fourth and fifth departments as follows: 1. Department of public affairs. 2. Department of revenue and finance. 3. Department of public safety. 4. Department of public works. 5. Department of parks and public property.

**N.J.S.A. 40:72-5. Jurisdiction of commission over departments and officers thereof** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The board of commissioners shall determine the powers and duties to be performed by each department and shall assign such powers and duties to each department as it may deem appropriate. The board shall prescribe the powers and duties of all officers and employees and may assign particular officers and employees to one or more departments and may require any officer or employee to perform duties in two or more departments if the work required of such officer or employee in such different departments be similar in character, and make such other rules and regulations as may be necessary or proper for the efficient and economical conduct of the business of the municipality.

**N.J.S.A. 40:72-6. Commissioners assigned to departments** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The board of commissioners shall, at the first regular meeting after the election of its members, designate by majority vote one commissioner to be director of the department of public affairs, one commissioner to be director of revenue and finance, one to be director of the department of public safety, one to be director of the department of public works, and one to be director of the department of parks and public property, except that upon the organization of a board of three commissioners, but three departments shall be designated, as hereinbefore in section 40:72-4 of this title provided and but three directors voted therefor. Such designation may be changed whenever it appears that the public service would be benefited thereby. The mayor may be designated director of such department as a majority of the members of the commission shall determine.

**N.J.S.A. 40:72-7. Subordinate boards and officers; appointment and removal** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The board of commissioners shall at the first meeting or as soon as may be after organization, create such subordinate boards and appoint such officers as it may deem necessary for the proper and efficient conduct of the affairs of the municipality. Any board created may be abolished, or any officer or employee appointed by the board of commissioners may be removed from office by it, at any time for cause, after public hearing, provided its action shall be taken in accordance with the civil service and tenure of office laws in municipalities where such laws have been adopted or are applicable and such action shall be subject to review by a proceeding in lieu of prerogative writ. Amended by L.1953, c. 37, p. 733, s. 239, eff. March 19, 1953.

**N.J.S.A. 40:72-10. Mayor; selection; no veto power** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> At the first meeting after their election the commissioners shall choose one of their number to preside at all meetings of the board. He shall be designated "mayor" but shall have no power to veto any measure.

**N.J.S.A. 40:72-11. Mayor; duties** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The mayor shall be president of the board and shall preside at its meetings, supervise all departments and report to the board for its action all matters requiring the attention of the board or any department.

**N.J.S.A. 40:72-12. Director of finance; when to act as mayor** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The director of the department of revenue and finance shall be vice president of the board and, in case of vacancy in the office of mayor, shall perform the duties of that office.

**N.J.S.A. 40:73-1. Qualifications sole test for election, appointment** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> All officers and employees shall be elected or appointed with reference to their qualifications and fitness, for the good of the public service and without reference to their political faith or party affiliations. No officer or candidate for office in any such municipality shall directly or indirectly give or promise any person any office, position, employment, benefit or anything of value for the purpose of influencing or obtaining the political support, aid or vote of any person, under the penalty of being disqualified to hold the office to which he may have been elected or appointed. Amended 2003, c.78.

**N.J.S.A. 40:73-6. Salaries of officers and employees; exceptions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> The salary or compensation of all officers and employees of the municipality shall be fixed by the board of commissioners, and shall be payable monthly, or at shorter periods as it shall determine. The salary or compensation of any member of the police or fire departments shall not be fixed at a less amount than that received by said member at the time of the adoption of chapters 70 to 76 of this title (s. 40:70-1 et seq.).

**N.J.S.A. 40:74-1. Certain ordinances and resolutions filed upon passage; ordinance required in certain cases** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> Except as otherwise required or permitted by law, every ordinance or resolution appropriating money, or ordering any street improvement or sewer, or authorizing the making of a contract or granting any franchises, or the right to occupy or use the streets, highways, bridges or public places of the municipality for any purpose, shall be complete in the form in which it is finally passed and remain on file with the municipal clerk for public inspection at least two weeks before the final passage or adoption thereof. No franchises, or right to occupy or use the streets, highways, bridges or public places in any municipality shall be granted, renewed or extended except by ordinance.

**N.J.S.A. 40:75-2. Subsequent commissioner; election and terms** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 40:75-2. On the second Tuesday in May in every fourth year thereafter there shall be elected at a regular municipal election held pursuant to the "Uniform Nonpartisan Elections Law," P.L.1981, c.379 (C.40:45-5 et seq.), the number of persons as hereinbefore provided as commissioners to serve for the term of 4 years and until their successors shall have been elected and duly qualified. The term of office of all succeeding commissioners shall commence at twelve o'clock noon on the third Tuesday of May next ensuing their election. If the election is held on the day of the general election in November pursuant to subsection a. …

### Ordinances, bonds and referendum

**N.J.S.A. 40:49-2. Procedure for passage; "governing body" defined** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 40:49-2. Except as otherwise provided in R.S.40:49-6 and 40:49-12, the procedure for the passage of ordinances shall be as follows: a. Every ordinance after being introduced and having passed a first reading, which first reading may be by title, shall be published in its entirety or by title or by title and summary at least once in a newspaper published and circulated in the municipality, if there be one, and if not, in a newspaper printed in the county and circulating in the municipality, together with a notice of the introduction thereof, the time and place when and where it will be further considered for final passage, a clear and concise statement prepared by the clerk of the governing body setting forth the purpose of the ordinance, and the time and place when and where a copy of the ordinance can be obtained without cost by any member of the general public who wants a copy of the ordinance. If there be only one such publication the same shall be at least one week prior to the time fixed for further consideration for final passage. If there be more than one publication, the first shall be at least one week prior to the time fixed for further consideration for final passage. b. At the time and place so stated in such publication, or at any time and place to which the meeting for the further consideration of the ordinance shall from time to time be adjourned, all persons interested shall be given an opportunity to be heard concerning the ordinance. …

**N.J.S.A. 40A:2-17. Adoption of bond ordinance, procedures** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> … A bond ordinance shall be finally adopted by the recorded affirmative votes of at least 2/3 of the full membership of the governing body. …

**N.J.S.A. 40A:2-18. Bond ordinance, effective date** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 40A:2-18. A bond ordinance shall take effect 20 days after the first publication of the ordinance or of a summary thereof after final adoption. A bond ordinance which authorizes obligations to fund, refund, renew, extend or retire obligations issued or authorized pursuant to this chapter, or notes or bonds issued or authorized pursuant to any act of which this chapter is a revision shall not be subject to referendum. L.1960, c.169, s.1; amended 2000, c.126, s.15.

**N.J.S.A. 40:74-5. Remonstrance against ordinance; petition; reconsideration; referendum; vote required for adoption** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> If within 20 days after the final passage of an ordinance, except ordinances, or any portion thereof, fixing the salaries, wages or compensation of the employees of the municipality, as defined in section 3 of the New Jersey Employer-Employee Relations Act, P.L.1941, c. 100 (C. 34:13A-3), or ordinances authorizing an improvement or the incurring of an indebtedness, other than for current expenses, where other requirements are made by law, or ordinances which by their terms or by law cannot become effective in the municipality unless submitted to the voters, or which by its terms authorizes a referendum in the municipality concerning the subject matter thereof, a petition signed by electors of the municipality equal in number to at least 15% of the entire vote cast at the last preceding general election at which members of the General Assembly were elected protesting against the passage of such ordinance, be presented to the board, it shall thereupon be suspended from going into operation and the board of commissioners shall reconsider the ordinance within 20 days of the presentation of the petition to the board. …

### Open Public Meetings Act

**N.J.S.A. 10:4-6. "Senator Byron M. Baer Open Public Meetings Act."** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 1. This act shall be known and may be cited as the "Senator Byron M. Baer Open Public Meetings Act." L.1975,c.231,s.1; amended 2006, c.70, s.2.

**N.J.S.A. 10:4-9. Meeting of public body; adequate notice to public; necessity; exceptions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> a. Except as provided by subsection b. of this section, or for any meeting limited only to consideration of items listed in section 7. b. no public body shall hold a meeting unless adequate notice thereof has been provided to the public. b. …

**N.J.S.A. 10:4-12. Meetings open to public; exceptions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 7. a. Except as provided by subsection b. of this section all meetings of public bodies shall be open to the public at all times. Nothing in this act shall be construed to limit the discretion of a public body to permit, prohibit, or regulate the active participation of the public at any meeting, except that a municipal governing body and a board of education shall be required to set aside a portion of every meeting of the municipal governing body or board of education, the length of the portion to be determined by the municipal governing body or board of education, for public comment on any governmental or school district issue that a member of the public feels may be of concern to the residents of the municipality or school district. b. A public body may exclude the public only from that portion of a meeting at which the public body discusses any: (1) matter which, by express provision of federal law, State statute, or rule of court shall be rendered confidential or excluded from the provisions of subsection a. …

**N.J.S.A. 10:4-13. Exclusion of public; resolution; adoption; contents** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> No public body shall exclude the public from any meeting to discuss any matter described in subsection 7. b. until the public body shall first adopt a resolution, at a meeting to which the public shall be admitted: a. Stating the general nature of the subject to be discussed; and b. Stating as precisely as possible, the time when and the circumstances under which the discussion conducted in closed session of the public body can be disclosed to the public. L.1975, c. 231, s. 8.

**N.J.S.A. 10:4-14. Minutes of meetings; availability to public** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> Each public body shall keep reasonably comprehensible minutes of all its meetings showing the time and place, the members present, the subjects considered, the actions taken, the vote of each member, and any other information required to be shown in the minutes by law, which shall be promptly available to the public to the extent that making such matters public shall not be inconsistent with section 7 of this act. L.1975, c. 231, s. 9.

**N.J.S.A. 10:4-15. Proceeding in lieu of prerogative writ to void action at nonconforming meeting; parties; limitation; corrective or remedial action** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> a. Any action taken by a public body at a meeting which does not conform with the provisions of this act shall be voidable in a proceeding in lieu of prerogative writ in the Superior Court, which proceeding may be brought by any person within 45 days after the action sought to be voided has been made public; provided, however, that a public body may take corrective or remedial action by acting de novo at a public meeting held in conformity with this act and other applicable law regarding any action which may otherwise be voidable pursuant to this section; and provided further that any action for which advance published notice of at least 48 hours is provided as required by law shall not be voidable solely for failure to conform with any notice required in this act. b. …

### Open Public Records Act

**N.J.S.A. 47:1A-1. Legislative findings, declarations** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 1. …

**N.J.S.A. 47:1A-1.1. Definitions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> … "Custodian of a government record" or "custodian" means in the case of a municipality, the municipal clerk and in the case of any other public agency, the officer officially designated by formal action of that agency's director or governing body, as the case may be. …

**N.J.S.A. 47:1A-5. Times during which records may be inspected, examined, copied; access; copy fees** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> … (1) Unless a shorter time period is otherwise provided by statute, regulation, or executive order, a custodian of a government record shall grant access to a government record or deny a request for access to a government record as soon as possible, but not later than seven business days after receiving the request, or 14 business days if the request is for a commercial purpose or if the records have to be reviewed by the public agency for the purpose of the agency's compliance with P. …

### Contracts, pay-to-play and ethics

**N.J.S.A. 40A:11-4. Contracts required to be advertised, disqualification of bidder** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 4. a. Every contract awarded by the contracting agent for the provision or performance of any goods or services, the cost of which in the aggregate exceeds the bid threshold, shall be awarded only by resolution of the governing body of the contracting unit to the lowest responsible bidder after public advertising for bids and bidding therefor, except as is provided otherwise in this act or specifically by any other law. The governing body of a contracting unit may, by resolution approved by a majority of the governing body and subject to subsections b. and c. of this section, disqualify a bidder who would otherwise be determined to be the lowest responsible bidder, if the governing body finds that it has had prior negative experience with the bidder. b. …

**N.J.S.A. 40A:11-5. Exceptions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 5. Any contract the amount of which exceeds the bid threshold may be negotiated and awarded by the governing body without public advertising for bids and bidding therefor and shall be awarded by resolution of the governing body if: (1) The subject matter thereof consists of: (a) (i) Professional services. The governing body shall in each instance state supporting reasons for its action in the resolution awarding each contract and shall forthwith cause to be printed once, in the official newspaper, a brief notice stating the nature, duration, service, and amount of the contract, and that the resolution and contract are on file and available for public inspection in the office of the clerk of the county or municipality, or, in the case of a contracting unit created by more than one county or municipality, of the counties or municipalities creating the contracting unit; or (ii) Extraordinary unspecifiable services. …

**N.J.S.A. 19:44A-20.5. Contributors to municipal committee of political party of elective officers; eligibility for municipal contracts** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 4. Notwithstanding the provisions of any other law to the contrary: a municipality, or any agency or instrumentality thereof, shall not enter into a contract having an anticipated value in excess of $17,500, as determined in advance and certified in writing by the municipality, agency or instrumentality, with a business entity, except a contract that is awarded pursuant to a fair and open process, if, during the preceding one-year period, that business entity has made a contribution that is reportable by the recipient under P.L.1973, c.83 (C.19:44A-1 et seq.), to any candidate committee of any person serving in an elective public office of that municipality when the contract is awarded; and a business entity that has entered into a contract having an anticipated value in excess of $17,500 with a municipality, or any agency or instrumentality thereof, except a contract that is awarded pursuant to a fair and open process, shall not make such a contribution, reportable by the recipient under P.L.1973, c.83 (C.19:44A-1 et seq.), to any candidate committee of any person serving in an elective public office of that municipality when the contract is awarded, during the term of that contract. …

**N.J.S.A. 19:44A-20.7. Definitions relative to certain campaign contributions** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> … "fair and open process" means, at a minimum, that the contract shall be: publicly advertised in newspapers or on the Internet website maintained by the public entity in sufficient time to give notice in advance of the contract; awarded under a process that provides for public solicitation of proposals or qualifications and awarded and disclosed under criteria established in writing by the public entity prior to the solicitation of proposals or qualifications; and publicly opened and announced when awarded. …

**N.J.S.A. 40A:9-22.5. Provisions requiring compliance by local government officers, employees** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> Local government officers or employees under the jurisdiction of the Local Finance Board shall comply with the following provisions: a. No local government officer or employee or member of his immediate family shall have an interest in a business organization or engage in any business, transaction, or professional activity, which is in substantial conflict with the proper discharge of his duties in the public interest; b. No independent local authority shall, for a period of one year next subsequent to the termination of office of a member of that authority: (1) award any contract which is not publicly bid to a former member of that authority; (2) allow a former member of that authority to represent, appear for or negotiate on behalf of any other party before that authority; or (3) employ for compensation, except pursuant to open competitive examination in accordance with Title 11A of the New Jersey Statutes and the rules and regulations promulgated pursuant thereto, any former member of that authority. The restrictions contained in this subsection shall also apply to any business organization in which the former authority member holds an interest. c. No local government officer or employee shall use or attempt to use his official position to secure unwarranted privileges or advantages for himself or others; d. No local government officer or employee shall act in his official capacity in any matter where he, a member of his immediate family, or a business organization in which he has an interest, has a direct or indirect financial or personal involvement that might reasonably be expected to impair his objectivity or independence of judgment; e. No local government officer or employee shall undertake any employment or service, whether compensated or not, which might reasonably be expected to prejudice his independence of judgment in the exercise of his official duties; f. …

**N.J.S.A. 40A:9-22.6. Annual financial disclosure statement** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 6. a. Local government officers shall annually file a financial disclosure statement. All financial disclosure statements filed pursuant to P.L.1991, c.29 shall include the following information which shall specify, where applicable, the name and address of each source and the local government officer's job title: (1) Each source of income, earned or unearned, exceeding $2,000 received by the local government officer or a member of his immediate family during the preceding calendar year. Individual client fees, customer receipts or commissions on transactions received through a business organization need not be separately reported as sources of income. …

### Salaries, budget caps, redevelopment and tax exemptions

**N.J.S.A. 40A:9-165. Salaries, wages or compensation of mayor or other chief executive; officers and employees; exceptions; referendum** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 40A:9-165. The governing body of a municipality, by ordinance, unless otherwise provided by law, shall fix and determine the salaries, wages or compensation to be paid to the officers and employees of the municipality, including the members of the governing body and the mayor or other chief executive, who by law are entitled to salaries, wages, or compensation. Salaries, wages or compensation fixed and determined by ordinance may, from time to time, be increased, decreased or altered by ordinance. No such ordinance shall reduce the salary of, or deny without good cause an increase in salary given to all other municipal officers and employees to, any tax assessor, chief financial officer, tax collector or municipal clerk during the term for which he shall have been appointed. …

**N.J.S.A. 40A:4-45.14. Permissible increase in appropriations** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 7. a. Notwithstanding the provisions of section 2, 3 or 4 of P.L.1976, c.68 (C.40A:4-45.2, 40A:4-45.3 or 40A:4-45.4) to the contrary, in any year for which the cost-of-living adjustment is equal to or less than 2.5%, a county may, by resolution approved by a majority vote of the full membership of the governing body, provide that in the local fiscal year to which the resolution applies, the tax levy of the county shall be increased by a percentage rate greater than the cost-of-living adjustment, but not to exceed 3.5% over the previous year's county tax levy. b. …

**N.J.S.A. 40A:12A-6. Investigation for determination as redevelopment area, public hearing, notice** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 6. a. No area of a municipality shall be determined a redevelopment area unless the governing body of the municipality shall, by resolution, authorize the planning board to undertake a preliminary investigation to determine whether the proposed area is a redevelopment area according to the criteria set forth in section 5 of P.L.1992, c.79 (C.40A:12A-5). Such determination shall be made after public notice and public hearing as provided in subsection b. of this section. The governing body of a municipality shall assign the conduct of the investigation and hearing to the planning board of the municipality. …

**N.J.S.A. 40A:20-12. Tax exemption, duration** (UPDATED THROUGH P.L.2026, c.90, and J.R.2)

> 12. The rehabilitation or improvements made in the development or redevelopment of a redevelopment area or area appurtenant thereto or for a redevelopment relocation housing project, pursuant to P.L.1991, c.431 (C.40A:20-1 et seq.), shall be exempt from taxation for a limited period as hereinafter provided. When housing is to be constructed, acquired or rehabilitated by an urban renewal entity, the land upon which that housing is situated shall be exempt from taxation for a limited period as hereinafter provided. …

### Statutes the Board's own documents cite most

| Citation | Times cited | First | Last |
|---|---|---|---|
| N.J.S.A. 10:4-6 (Open Public Meetings Act) | 1158 | 2008-01-02 | 2026-12-15 |
| N.J.S.A. 52:27BB-10 | 993 | 2012-12-31 | 2026-10-20 |
| N.J.S.A. 10:4-8 | 666 | 2015-02-17 | 2026-12-15 |
| N.J.S.A. 19:44A-20.5 | 617 | 2008-08-05 | 2026-11-05 |
| N.J.S.A. 40A:4-57 | 608 | 2012-12-31 | 2026-11-05 |
| N.J.S.A. 40A:11-1 (Local Public Contracts Law) | 503 | 2008-01-02 | 2026-11-05 |
| N.J.S.A. 40A:2-1 (Local Bond Law) | 417 | 2009-10-20 | 2026-06-16 |
| N.J.S.A. 40A:4-87 | 334 | 2008-05-06 | 2026-10-06 |
| N.J.S.A. 19:44A-20.4 | 302 | 2008-01-15 | 2026-11-05 |
| N.J.S.A. 47:1A-1 (Open Public Records Act) | 274 | 2008-01-15 | 2026-11-05 |
| N.J.S.A. 40A:4-1 (Local Budget Law) | 178 | 2008-01-02 | 2026-11-05 |
| N.J.A.C. 5:23-4.17 | 176 | 2011-05-03 | 2020-05-05 |
| N.J.S.A. 40A:11-5 | 166 | 2008-01-02 | 2026-11-05 |
| N.J.S.A. 40A:4-20 | 144 | 2011-09-06 | 2026-03-17 |
| N.J.S.A. 19:44A-20.4 (Pay-to-Play) | 133 | 2008-01-15 | 2026-11-05 |
| N.J.S.A. 40A:12A-1 | 119 | 2009-05-19 | 2026-08-04 |
| N.J.S.A. 19:44A-20.7 (Fair and Open Process) | 115 | 2008-03-18 | 2026-11-05 |
| N.J.S.A. 43:21-3 | 113 | 2011-05-03 | 2020-05-05 |
| N.J.S.A. 39:4-197.5 | 109 | 2012-03-06 | 2026-12-01 |
| N.J.S.A. 40:55D-1 (Municipal Land Use Law) | 101 | 2008-01-02 | 2026-10-20 |
| N.J.S.A. 40A:11-1 | 100 | 2008-01-02 | 2026-11-05 |
| N.J.S.A. 40A:12A-1 (Local Redevelopment and Housing Law) | 96 | 2014-03-18 | 2026-07-07 |
| N.J.A.C. 5:30-6.5 | 91 | 2009-08-18 | 2026-07-07 |
| N.J.S.A. 40A:2-8 | 89 | 2010-10-05 | 2012-08-07 |
| N.J.S.A. 40A:11-11 | 86 | 2009-01-20 | 2026-11-05 |
| N.J.S.A. 20A:11-1 | 80 | 2015-04-21 | 2026-11-05 |
| N.J.S.A. 40A:12A-5 | 78 | 2014-03-18 | 2026-08-04 |
| N.J.S.A. 40A:4-14 | 76 | 2010-05-18 | 2026-06-04 |
| N.J.S.A. 40A:4-45.14 | 74 | 2008-03-18 | 2026-05-05 |
| N.J.A.C. 7:13 | 73 | 2021-03-16 | 2026-10-20 |


## 11. Asking the agent

```bash
python boc_agent.py "How did Commissioner Tucci vote on the Sirchie truck contract?"
python boc_agent.py "When was Ordinance 3407 adopted, and by what vote?"
python boc_agent.py "Who was Mayor on 2014-06-01?"
python boc_agent.py "List every NAY vote by Commissioner Evans"
python eval_boc.py            # the ground-truth checks
python report_boc.py          # rebuild this report
```
Every answer cites file and page with a verbatim quote, or shows the read-only SQL and its rows. Without a GOOGLE_API_KEY the agent runs in evidence mode: it returns the matching rows and quotes without a written summary.

