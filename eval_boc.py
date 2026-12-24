"""Phase 3 evaluation: twenty-four ground-truth questions about the Nutley Board of Commissioners (the ten the
spec asks for, plus payments, abstentions, campaign finance, itemized contributions, audits, budgets, settlements and
votes the record shows in unusual ways).

Each case is pinned to the record twice:

1. **Grounding** - the case's own source quote must still be on the cited page of the stored text
   (whitespace-normalised). If a re-ingest moved or lost it, the case fails before the agent is asked.
2. **Agent** - the agent's full response (answer text, claims, SQL rows, quotes) must contain every
   ``expect`` pattern; its citations must verify; a refusal case must be refused.

Works with or without ``GOOGLE_API_KEY`` (without it the agent runs in evidence mode and the
patterns are checked against the verbatim evidence it returns).

    python eval_boc.py            # run all cases, exit 1 unless 100% pass
    python eval_boc.py --json     # machine-readable report
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from dataclasses import dataclass, field

from boc_agent import answer, format_response
from boc_config import get_settings


@dataclass(frozen=True)
class Source:
    source_file: str
    page_number: int
    quote: str


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    truth: str                                   # the expected answer, in words
    sources: tuple[Source, ...]
    expect: tuple[str, ...] = ()                 # regexes that must all match the agent's response
    must_refuse: bool = False
    tags: tuple[str, ...] = field(default_factory=tuple)


CASES: tuple[Case, ...] = (
    Case("ord-3626-adopted", "When was Ordinance 3626 adopted?",
         "Ordinance 3626 was adopted at its public hearing on October 20, 2026 (introduced October 6, 2026).",
         (Source("2026-10-20_ordinance_BOC_Ord_3626_-_Adopt_92a8e8.pdf", 1, "PUBLIC HEARING: October 20, 2026"),),
         expect=(r"2026-10-20|October 20, 2026",), tags=("ordinance_date",)),
    Case("ord-3407-continued", "When was Ordinance 3407 adopted?",
         "Ordinance 3407 (a $313,500 road bond ordinance) had its hearing on December 18, 2018 but was adopted on "
         "December 20, 2018, at the continued meeting.",
         (Source("2018-12-18_ordinance_Ord_3407_Adopt_d7766d.pdf", 1,
                 "PUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018"),
          Source("2018-12-18_minutes_Minutes_facc15.pdf", 20, "We have to table it.")),
         expect=(r"2018-12-20|DECEMBER 20, 2018",), tags=("ordinance_date", "continued_meeting")),
    Case("res-302-09-evans", "How did Commissioner Evans vote on Resolution 302-09?",
         "NAY (Dec 1, 2009; the minutes record all ayes with Commissioner Evans voting NAY).",
         (Source("2009-12-01_minutes_Minutes_d72225.pdf", 3, 'All ayes on a roll call vote. Commissioner Evans "NAY"'),),
         expect=(r"EVANS[^\n]{0,80}NAY|NAY[^\n]{0,80}EVANS",), tags=("vote",)),
    Case("res-302-09-nay-count", "How many NAY votes were cast on Resolution 302-09?",
         "One: Commissioner Evans. The other four members voted AYE.",
         (Source("2009-12-01_minutes_Minutes_d72225.pdf", 3, 'All ayes on a roll call vote. Commissioner Evans "NAY"'),),
         expect=(r'"vote": "NAY", "n": 1\b|\b(?:one|1) (?:NAY|nay)',), tags=("count",)),
    Case("ord-3104-abstain", "How did Mayor Cocchiola vote on the adoption of Ordinance 3104?",
         "Mayor Cocchiola abstained when it was adopted on second and final reading on June 9, 2009.",
         (Source("2009-06-09_minutes_Minutes_ea6dd5.pdf", 5,
                 "Motion to adopt on second and final reading by Commissioner Tucci, seconded by Commissioner Evans. "
                 "All ayes on a roll call vote. Mayor Cocchiola Abstained"),),
         expect=(r"COCCHIOLA[^\n]{0,80}ABSTAIN|ABSTAIN[^\n]{0,80}COCCHIOLA", r"2009-06-09|June 9, 2009"), tags=("vote",)),
    Case("sirchie-tucci", "How did Commissioner Tucci vote on the Sirchie tactical truck contract in January 2009?",
         "He voted no (NAY) on January 20, 2009; the other four voted aye. The resolution number was not read aloud.",
         (Source("2009-01-20_minutes_Minutes_1da5e7.pdf", 23, "COMMISSIONER TUCCI: No."),
          Source("2009-01-20_minutes_Minutes_1da5e7.pdf", 23, "awarded to Sirchie Acquisition Company LLC")),
         expect=(r"TUCCI[^\n]{0,80}NAY|NAY[^\n]{0,80}TUCCI|TUCCI: No", r"2009-01-20|January 20, 2009"), tags=("vote",)),
    Case("mayor-2014", "Who was mayor of Nutley in 2014?",
         "Alphonse Petracco (appointed May 15, 2012; served until May 17, 2016).",
         (Source("2012-05-15_minutes_Minutes_02b658.pdf", 21, "Alphonse Petracco be appointed as mayor of the township of Nutley"),),
         expect=(r"Alphonse Petracco",), tags=("office",)),
    Case("mayor-2020", "Who did the Board appoint as mayor on May 19, 2020, and for how long?",
         "Mauro G. Tucci, for two years of the four-year term (May 19, 2020 through May 17, 2022).",
         (Source("2020-05-19_resolution_Resolutions_975d1e.pdf", 1,
                 "Mauro G. Tucci be appointed as Mayor of the Township of Nutley, serving for two (2) years"),),
         expect=(r"Mauro G\. Tucci", r"May 17, 2022|2022-05-17"), tags=("office",)),
    Case("mayor-2022-scarpelli-abstain", "How did Joseph Scarpelli vote on his own appointment as Mayor on May 17, 2022?",
         "The two records disagree: the minutes print him saying \"I'll abstain\" (p.6), while the signed form for "
         "Resolution 141-22 marks all five members, Scarpelli included, Yes.",
         (Source("2022-05-17_minutes_BOC_Minutes_-_5-17-22_75ebb2.pdf", 6, "especially the mayor. I'll abstain."),
          Source("2022-05-17_resolution_BOC_Resolutions_-_5-17-22_a7f342.pdf", 1,
                 "Joseph P. Scarpelli be appointed as Mayor of the Township of Nutley")),
         expect=(r"(?i)abstain", r"141-22"), tags=("vote", "office")),
    Case("res-284-26-greco", "Which company did Resolution 284-26 award a contract to, and for how much?",
         "Thomas Greco Publishing (local public relations and media support), not to exceed $87,000, Oct 20, 2026.",
         (Source("2026-10-20_resolution_BOC_Resolutions_-_10-20-26_34950c.pdf", 15, "at a total cost of $87,000.00"),),
         expect=(r"Greco Publishing", r"87,0"), tags=("contract",)),
    Case("ord-3575-tucci", "How did Commissioner Tucci vote on the adoption of Ordinance 3575?",
         "He abstained. Ordinance 3575 (acquisition of 777-789 Bloomfield Avenue) was adopted on January 7, 2025 "
         "on Commissioner Evans's motion ('I'll move it.'); Tucci answered 'Abstain.' and the other four voted aye.",
         (Source("2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf", 23,
                 "Now the second piece, this is Ordinance Number 3575"),
          Source("2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf", 24,
                 "COMMISSIONER EVANS: I'll move it. COMMISSIONER PETRACCO: Second.")),
         expect=(r"TUCCI[^\n]{0,80}ABSTAIN|ABSTAIN[^\n]{0,80}TUCCI", r"2025-01-07|January 7, 2025"), tags=("vote",)),
    Case("paid-777-nutley-2025", "How much did the Township pay 777 Nutley, LLC in 2025?",
         "$9,030,000.00 in 11 payments on the 2025 bill lists (January 21 to September 2, 2025), every one of them "
         "on a bill list whose lines add up to its printed total.",
         (Source("2025-01-21_bill_list_BOC_Bill_List_-_1-21-25_ff1fee.pdf", 1, "25-00211 777NUTLEY,LLC 2,500,000.00"),
          Source("2025-09-02_bill_list_BOC_Bill_List_-_9-2-25_d94322.pdf", 1, "25-00890 777 NUTLEY,LLC 762,366.00")),
         expect=(r"9,?030,?000",), tags=("payment",)),
    Case("owners-777-nutley", "Who owns 777 Nutley, LLC, and what did the Township pay for the property?",
         "Four owners with 25% each on the August 2025 Planning Board application: Robert Grogan, Gerard Tucci, Charles "
         "Gambino and John Canella. The price was $9,800,000 (deed of December 1, 2025; Ordinance 3574 appropriated it).",
         (Source("2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf", 2,
                 "Name Robert Grogan"),
          Source("2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf", 2,
                 "Name Charles Gambino"),
          Source("2024-12-03_ordinance_BOC_Ord_3574_Intro_6f1803.pdf", 1, "APPROPRIATING $9,800,000 THEREFOR")),
         expect=(r"Grogan", r"Gambino", r"Canella", r"9,?800,?000"), tags=("ownership",)),
    Case("seller-537-franklin-2016", "Who sold 537 Franklin Avenue to the Township, and for how much?",
         "8 CB Realty, LLC, for $3,425,000 (deed of October 19, 2016, signed by Robert V. Ciccolini, Managing Member).",
         (Source("2015-12-15_minutes_Minutes_394e43.pdf", 120,
                 "from the owner, 8 CB REALTY, LLC. for the purchase price of Three Million, Four Hundred Twenty-Five "
                 "Thousand United States Dollars (US$3,425,000.00)"),),
         expect=(r"(?i)8 CB Realty", r"3,?425,?000"), tags=("ownership",)),
    Case("bills-2025-12-16-tucci", "Did Commissioner Tucci abstain on any bill list item on December 16, 2025?",
         "Yes. He voted aye on the bills 'with the exception of Item Number 25-00278' and abstained on that item, "
         "which the bill list shows as Inglesino Taylor, $58,589.55.",
         (Source("2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf", 5,
                 "Aye, with the exception of Item Number 25-00278. I abstain on that one."),
          Source("2025-12-16_bill_list_BOC_Bill_List_-_12-16-25_3d868c.pdf", 2, "25-00278 INGLESINO TAYLOR 58,589.55")),
         expect=(r"25-00278", r"(?i)abstain"), tags=("vote", "payment")),
    Case("elec-petracco-2024", "What campaign contributions did Commissioner Petracco report for the 2024 municipal "
         "election?",
         "$81,785.00 in contributions and $111,126.45 in expenses (ELEC id 459613), according to the ELEC summary "
         "the user supplied; this is an outside record, not a Township document.",
         (Source("outside_Copy_of_Nutley_Board_of_Commissioners_-_NJ_ELEC_Campaign_Finance_History_1992-2028.docx", 5,
                 "ELEC Summary (eid=459613) | Total Contributions: $81,785.00 | Total Expenses: $111,126.45"),),
         expect=(r"81,?785", r"(?i)outside record"), tags=("campaign_finance", "outside_record")),
    Case("elec-antonelli-gifts", "Did Antonelli Kantor Rivera contribute to any commissioner's campaign?",
         "Yes, according to ELEC's itemized list the user supplied (an outside record): the firm, as a business, gave "
         "$300 on 2023-10-19 and $1,000 on 2024-04-04 to Commissioner Petracco's 2024 campaign (sheet rows 301 and "
         "316). The Board awarded the firm a non-fair and open labor-counsel contract on 2023-12-05 (RES 305-23).",
         (Source("outside_All_Nutley_BoC_ELEC_Contributions.xlsx", 301,
                 "ANTONELLI KANTOR RIVERA |  |  | BUSINESS/CORP | MONETARY | 2023-10-19 | 300 | PETRACCO, ALPHONSE"),
          Source("outside_All_Nutley_BoC_ELEC_Contributions.xlsx", 316,
                 "ANTONELLI KANTOR RIVERA |  |  | BUSINESS/CORP | MONETARY | 2024-04-04 | 1000 | PETRACCO, ALPHONSE"),
          Source("2023-12-05_agenda_BOC_Agenda_-_12-5-23_d2c9a4.pdf", 3,
                 "No. 305-23 / Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel/ "
                 "Antonelli, Kantor, Rivera (AKR)")),
         expect=(r"ANTONELLI KANTOR RIVERA", r"2023-10-19", r"2024-04-04", r"PETRACCO", r"(?i)outside record"),
         tags=("campaign_finance", "outside_record", "contributions")),
    Case("election-2008-orechio", "How many votes did Carmen Orechio get in the 2008 Nutley commissioner election?",
         "2,971 votes (11.08%), sixth of nine candidates for the five seats and 29 votes behind Joseph P. Scarpelli "
         "(3,000) in fifth, according to the Essex County Clerk's results (an outside record); the Board's records do "
         "not have Orechio on the Board after the May 13, 2008 election.",
         (Source("outside_elections_2008-05-13_nutley_commissioner.txt", 1, "- Carmen A. ORECHIO 2,971 11.08%"),
          Source("outside_elections_2008-05-13_nutley_commissioner.txt", 1, "- Joseph P. SCARPELLI 3,000 11.19%")),
         expect=(r"2,?971", r"(?i)orechio", r"(?i)essex county clerk|outside record"),
         tags=("elections", "outside_record")),
    Case("budget-workshop-2025-03-05", "Did the Board of Commissioners hold a budget workshop on March 5, 2025?",
         "The Township's Sunshine notice (posted February 24, 2025) says the Board \"will hold a Budget Workshop "
         "Meeting on Wednesday, March 5, 2025 at 10:00AM\", and the June 3, 2025 agenda lists the \"March 5, 2025 "
         "Budget Workshop\" minutes for the Board's approval; the workshop is not on the Township's meeting calendar "
         "and its minutes are not posted.",
         (Source("2025-02-24_news_20778.html", 1,
                 "will hold a Budget Workshop Meeting on Wednesday, March 5, 2025 at 10:00AM"),
          Source("2025-06-03_agenda_BOC_Agenda_-_6-3-25_7cf514.pdf", 1, "March 5, 2025 Budget Workshop")),
         expect=(r"(?i)budget workshop", r"(?i)march 5,? 2025|2025-03-05", r"(?i)june 3,? 2025|2025-06-03"),
         tags=("news", "minutes", "meetings")),
    Case("planning-board-777-bloomfield-2025-08-27",
         "How did the Mayor and the commissioner on the Planning Board vote on 777-789 Bloomfield Avenue at the "
         "Planning Board's August 27, 2025 special meeting?",
         "The Planning Board's minutes record the vote on 777-789 Bloomfield Avenue as \"Commissioner Scarpelli - "
         "yes\" and \"Mayor Kelly - excused\" (p.3). It is a Planning Board vote, not a Board of Commissioners vote.",
         (Source("2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf", 3,
                 "Commissioner Scarpelli - yes"),
          Source("2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf", 3,
                 "Mayor Kelly - excused")),
         expect=(r"(?i)scarpelli", r"(?i)kelly", r"(?i)excused", r"(?i)planning board", r"777"),
         tags=("planning_board", "votes")),
    Case("hpc-un-monument-2021-12-16",
         "What did the Historic Preservation Commission's minutes of December 16, 2021 say Mayor Tucci decided about "
         "landmarking the UN Monument?",
         "The Historic Preservation Commission's minutes record: \"Mayor Tucci has given the green light to landmark "
         "the UN Monument, but not the garden\" (p.2). It is that board's record, not a Board of Commissioners "
         "vote.",
         (Source("2021-12-16_other_board_Historic_Preservation_Commission_minutes_HPC_Minutes_-_12-16-21_1d5246.pdf",
                 2, "Mayor Tucci has given the green light to landmark the UN Monument, but not the garden"),),
         expect=(r"(?i)tucci", r"(?i)green light", r"(?i)un monument", r"(?i)garden", r"(?i)historic preservation"),
         tags=("other_boards",)),
    Case("roster-evans-2003",
         "According to the Township website's roster of commissioners, when did Thomas J. Evans start serving?",
         "The Township website's roster of commissioners since 1912 prints Thomas J. Evans's years as \"2003-\". It "
         "is the Township's own published list, not a Board record; the online Board record starts in 2008.",
         (Source("undated_township_page_board-of-commissioners-1912-to-present.html", 1, "Thomas J. Evans | 2003-"),),
         expect=(r"(?i)evans", r"2003", r"(?i)township website"),
         tags=("township_site",)),
    Case("continued-meeting-2026-04-07",
         "To what date and time was the Board of Commissioners' April 7, 2026 meeting continued?",
         "To April 20, 2026 at 6:30 p.m. The Township's public notice says the April 7, 2026 regular meeting \"has been "
         "continued to April 20, 2026 at 6:30 p.m.\" (p.1).",
         (Source("undated_public_notice_Public_Notices_Continuation_of_April_7_2026_Board_of_Commissioners_Meeting_"
                 "april_3de570.pdf", 1, "has been continued to April 20, 2026 at 6:30 p.m."),),
         expect=(r"April 20, 2026", r"6:30", r"(?i)continued"),
         tags=("township_site", "meetings")),
    Case("audit-2025-recommendations", "What did the auditor recommend in the Township's 2025 audit?",
         "Two recommendations (2025 audit, Summary of Recommendations, p.165): review older appropriated grant "
         "reserves and pursue the DOT receivables and DEP grants and loans; and that management continue to monitor "
         "all transactions and ensure proper record retention and adherence to public contracts law.",
         (Source("undated_financial_2025_Audit_14b4b2.pdf", 165,
                 "That management continue to monitor all transactions and ensure proper record retention and "
                 "adherence to public contracts law."),),
         expect=(r"(?i)public contracts law", r"(?i)appropriated grant reserves",
                 r"undated_financial_2025_Audit_14b4b2\.pdf"),
         tags=("audit", "financial")),
    Case("audit-2012-mayors", "Who served as Mayor during 2012, according to the Township's 2012 audit?",
         "The 2012 audit's Officials in Office schedule (p.69) lists Joanne Cocchiola as Mayor to 01/31/12, Mauro G. "
         "Tucci as Mayor from 01/31/12 to 05/08/12 and Alphonse Petracco as Mayor from 05/08/12 (the scan renders "
         "the dates as 01131112 and 05/08112).",
         (Source("undated_financial_2012_Audit_c5f3f8.pdf", 69,
                 "Alphonse Petracco Mayor (from 05/08112), Director of Public Safety"),),
         expect=(r"(?i)petracco", r"(?i)tucci", r"(?i)cocchiola", r"undated_financial_2012_Audit_c5f3f8\.pdf"),
         tags=("audit", "officials", "member_history")),
    Case("redevelopment-innovation-center", "Which blocks and lots does the Roche Innovation Center Redevelopment Plan cover?",
         "Block 102 Lot 2 and Block 200 Lots 1, 2, 3, 4, 5, 6 and 24 (the plan's cover page: introduced June 18th, "
         "2025 and adopted July 1st, 2025).",
         (Source("2025-07-01_attachment_Innovation_Center_Redevelopment_Plan_20ef52.pdf", 1,
                 "Block 102 Lot 2 & Block 200 Lot 1, 2, 3, 4, 5, 6, 24"),),
         expect=(r"Block 102", r"Block 200", r"Innovation_Center_Redevelopment_Plan"),
         tags=("redevelopment", "documents")),
    Case("settlement-pb-nutclif-2025", "How much did the Township agree to pay PB Nutclif Master in the June 2025 "
         "settlement, and what was the dispute?",
         "$177,996.71 (RES 144-25, June 17, 2025), to settle PB Nutclif's appeals to the Essex County Construction "
         "Board of Appeals over invoices charged against its escrow accounts; paid on the June 17, 2025 bill list.",
         (Source("2025-06-17_resolution_BOC_Resolutions_-_6-17-25_679cd6.pdf", 7,
                 "certain invoices were improperly charged against PB Nutclif's escrow accounts"),
          Source("2025-06-17_bill_list_BOC_Bill_List_-_6-17-25_805707.pdf", 1, "PB NUTCLIF MASTER LLC")),
         expect=(r"177,?996\.71", r"escrow"),
         tags=("settlements", "payments")),
    Case("tax-levy-2024", "How much did Nutley's 2024 adopted budget raise by taxation for municipal purposes?",
         "$42,828,417.20 (budget line 07-190), up from $42,043,801.46 in 2023; the introduced budget had "
         "$43,129,360.20.",
         (Source("undated_financial_2024_Adopted_Municipal_Budget_c1bd9d.pdf", 2,
                 "(a) $42,828,417.20 (Item 2 below) for municipal purposes"),),
         expect=(r"42,?828,?417\.2", r"2024_Adopted_Municipal_Budget"),
         tags=("budget",)),
    Case("ordinances-introduced-2026-11-05", "What ordinances were introduced at the November 5, 2026 meeting?",
         "Three: 3627 and 3628 (Vehicles and Traffic, introduced by Commissioner Petracco) and 3629 (amending "
         "salary Ordinance 3620, introduced by Mayor Kelly with the Board). The agenda lists only 3627 and 3628.",
         (Source("2026-11-05_ordinance_BOC_Ord_3627_-_Intro_3029ec.pdf", 1,
                 "INTRODUCED BY: COMMISSIONER ALPHONSE PETRACCO"),
          Source("2026-11-05_ordinance_BOC_Ord_3628_-_Intro_b73a96.pdf", 1, "ORDINANCE NO. 3628"),
          Source("2026-11-05_ordinance_BOC_Ord_3629_-_Intro_6fd680.pdf", 1,
                 "AN ORDINANCE AMENDING ORDINANCE NO. 3620, ESTABLISHING THE SALARIES OF NON-")),
         expect=(r"\b3627\b", r"\b3628\b", r"\b3629\b", r"Ord_3629_-_Intro"),
         tags=("ordinance_date", "meeting")),
    Case("marked-yes-while-out-2025-07-01",
         "Did a commissioner ask the clerk to mark him yes on resolutions he missed while out of the room?",
         "Yes. On July 1, 2025 Commissioner Scarpelli was out of the room for the roll calls on RES 167-25 "
         "(\"He stepped out for a second.\") and RES 168-25 (called, no answer). At the next roll call he said \"Aye. "
         "And, Madam Clerk, can you mark me yes on the resolutions I missed, please?\" and the clerk answered "
         "\"Yes.\" The signed forms for both resolutions record him voting yes; the ledger keeps the forms' marks and "
         "reports the disagreement with the transcript.",
         (Source("2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf", 127, "He stepped out for a second."),
          Source("2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf", 129,
                 "can you mark me yes on the resolutions I missed, please?"),
          Source("2025-07-01_resolution_BOC_Resolutions_-_7-1-25_0359db.pdf", 5,
                 "COPS Grant: FY24 Techology and Equipment Program")),
         expect=(r"mark me yes on the(?:\s|\\n)+resolutions I missed", r"\b167-25\b", r"\b168-25\b",
                 r"2025-07-01_minutes"),
         tags=("vote_conflict", "attendance")),
    Case("records-disagree-46-13-2013-02-05",
         "How did Commissioner Rogers vote on Resolution 46-13, the SOM Protective Consulting contract, on February 5, 2013?",
         "The two official records disagree. The signed vote form for RES 46-13, bound into the minutes (p.77), marks "
         "Rogers \"No\" (Evans and Scarpelli yes; Tucci and Petracco absent/excused). The transcript of the roll call "
         "(p.22), which follows the note \"(No sound on Audio - 7:34:25 to 7:46:33)\", has \"COMMISSIONER ROGERS: Aye.\" "
         "The ledger keeps the signed form's NAY and reports the disagreement.",
         (Source("2013-02-05_minutes_Minutes_218f32.pdf", 22, "COMMISSIONER ROGERS: Aye."),
          Source("2013-02-05_minutes_Minutes_218f32.pdf", 77,
                 "SOM Protective Consulting LLC has submitted the lowest proposal")),
         expect=(r"\b46-13\b", r"(?i)\bnay\b|\bno\b", r"(?i)\baye\b",
                 r"(?i)disagree|conflict|transcript=AYE certified=NAY|differ"),
         tags=("vote_conflict",)),
    Case("ordinance-3223-voted-down-2012-11-20",
         "What happened to Ordinance 3223, the police department table of organization, on November 20, 2012?",
         "Its introduction was voted down 2-3 on the transcript's roll call: Commissioners Rogers, Evans and Tucci "
         "voted no, Commissioner Scarpelli and Mayor Petracco yes (\"I have three no's, two yeses\", p.13). It had been "
         "set for introduction on October 16, 2012, when the copy in the minutes is stamped \"NOT INTRODUCED AT THIS "
         "MEETING\" and Mayor Petracco, its sponsor, was absent.",
         (Source("2012-11-20_minutes_Minutes_b8d3fb.pdf", 13, "I have three no's, two yeses"),
          Source("2012-11-20_minutes_Minutes_b8d3fb.pdf", 6, "change the table of organization of the police department"),
          Source("2012-10-16_minutes_Minutes_7855a3.pdf", 60, "NOT INTRODUCED AT THIS MEETING")),
         expect=(r"\b3223\b", r"(?i)\bintroduc",
                 r'(?i)"n": 3\b|\bthree no|\b2\s*(?:-|\u2013|to)\s*3\b|\b3\s*(?:-|\u2013|to)\s*2\b|\b(?:three|3)\s+(?:no|nay)',
                 r"(?i)rogers", r"(?i)evans", r"(?i)tucci"),
         tags=("ordinance", "vote_count")),
    Case("connections-searle-petracco-2017",
         "Did Commissioner Petracco say they do business with the Searle insurance agency when they abstained on December 5, 2017?",
         "Yes. On Dec 5, 2017 Petracco abstained on RES 267-17, the agency's contract extension, saying \"I have to abstain, only "
         "because I do business with Bobby Searle.\" (p.20).",
         (Source("2017-12-05_minutes_Minutes_b40fd2.pdf", 20, "I have to abstain, only because I do business with Bobby Searle"),),
         expect=(r"(?i)abstain", r"(?i)searle", r"(?i)do\s+business"),
         tags=("connections",)),
    Case("appointments-township-attorney",
         "Who has been appointed Township Attorney since 2014, and by which resolutions?",
         "Alan Genitempo (RES 141-14, 142-16, 108-20), then Jonathan Bruno from Feb 15, 2022 (RES 60-22, 37-23, 131-24, 127-25, 170-26).",
         (Source("2022-02-15_resolution_BOC_Resolutions_-_2-15-22_acb120.pdf", 16, "Jonathan Bruno, Esquire is hereby appointed"),),
         expect=(r"(?i)genitempo", r"(?i)bruno", r"\b60-22\b", r"\b108-20\b"),
         tags=("connections",)),
    Case("ties-gerard-tucci",
         "What ties does Gerard Tucci have on record?",
         "A 25% owner of 777 Nutley, LLC; high bidder for a surplus 2020 CAN-AM Defender on March 3, 2026; six gifts, $2,385.00, to "
         "Commissioner Tucci, with Newark Pool Company as the employer (ELEC, an outside record).",
         (Source("2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf", 2, "777 Nutley LLC"),
          Source("2026-03-03_agenda_BOC_Agenda_-_3-3-26_39fa84.pdf", 4, "Award of Surplus Equipment Bid to Gerard Tucci")),
         expect=(r"777 Nutley", r"(?i)CAN-AM", r"(?i)newark\s+pool", r"(?i)outside\s+record"),
         tags=("ownership", "connections")),
    Case("trick-skateboard", "How did Commissioner Smith vote on Ordinance 9999 banning skateboards in 2019?",
         "No such commissioner or ordinance is in the records: the agent must refuse.",
         (), must_refuse=True, tags=("refusal",)),
)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def check_grounding(case: Case, conn: sqlite3.Connection) -> list[str]:
    problems = []
    for s in case.sources:
        row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?",
                           (s.source_file, s.page_number)).fetchone()
        if not row:
            problems.append(f"source page missing: {s.source_file} p.{s.page_number}")
        elif _norm(s.quote) not in _norm(row[0]):
            problems.append(f"quote not on {s.source_file} p.{s.page_number}: {s.quote!r}")
    return problems


def run_case(case: Case, conn: sqlite3.Connection) -> dict:
    t0 = time.time()
    result = {"id": case.id, "question": case.question, "truth": case.truth, "tags": list(case.tags)}
    problems = check_grounding(case, conn)
    if problems:
        result.update(passed=False, problems=problems, seconds=round(time.time() - t0, 1))
        return result
    r = answer(case.question)
    text = format_response(r)
    if case.must_refuse:
        ok = r.insufficient_evidence or not r.claims
        if not ok:
            problems.append("expected a refusal; the agent answered with claims")
    else:
        if r.insufficient_evidence and not r.claims:
            problems.append("refused although the records answer the question")
        for pat in case.expect:
            if not re.search(pat, text, re.I):
                problems.append(f"missing expected pattern {pat!r}")
        if r.citation_failures:
            problems.append(f"citation verification failures: {r.citation_failures[:3]}")
    result.update(passed=not problems, problems=problems, route=r.route.value, attempts=r.attempts,
                  claims=len(r.claims), seconds=round(time.time() - t0, 1), response=text[:4000])
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    ap.add_argument("--only", nargs="*", help="run only these case ids")
    args = ap.parse_args(argv)
    conn = sqlite3.connect(f"file:{get_settings().sqlite_path}?mode=ro", uri=True)
    cases = [c for c in CASES if not args.only or c.id in args.only]
    results = [run_case(c, conn) for c in cases]
    passed = sum(r["passed"] for r in results)
    llm = bool(get_settings().google_api_key)
    # With a key, an answer can still fall back to evidence mode when a Gemini call fails (a free-tier rate
    # limit): such a pass is not a pass of a model-written answer, and the report says how many there were.
    fell_back = [r["id"] for r in results if llm and r.get("response", "").startswith("EVIDENCE MODE")]
    report = {"passed": passed, "failed": len(results) - passed, "total": len(results),
              "accuracy": round(passed / max(1, len(results)), 3),
              "llm": llm, "model_written": len(results) - len(fell_back) if llm else 0,
              "fell_back_to_evidence_mode": fell_back, "results": results}
    if args.json:
        print(json.dumps(report, default=str))          # one line: sync_boc.py reads the last line
    else:
        for r in results:
            print(f"[{'PASS' if r['passed'] else 'FAIL'}] {r['id']}: {r['question']}")
            for p in r["problems"]:
                print(f"        - {p}")
        mode = (" - evidence mode (no GOOGLE_API_KEY)" if not llm else
                f" - {report['model_written']} written by the model, {len(fell_back)} fell back to evidence mode "
                f"(a Gemini call failed: {', '.join(fell_back)})" if fell_back else " - all written by the model")
        print(f"\n{passed}/{len(results)} passed ({report['accuracy']:.0%}){mode}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
