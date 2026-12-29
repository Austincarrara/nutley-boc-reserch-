"""SQLite schema, write helpers for ingestion, and a hardened read-only query path.

The agent only ever touches the database through :func:`run_readonly_select`,
which enforces SELECT-only access in three independent layers:

1. a static check (single statement, must start with SELECT or WITH),
2. a read-only connection (``mode=ro`` URI plus ``PRAGMA query_only``),
3. an SQLite authorizer callback that denies every action except reads.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from boc_config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS processed_files (
    sha256        TEXT PRIMARY KEY,
    source_file   TEXT NOT NULL,
    source_url    TEXT,
    meeting_date  TEXT,            -- ISO yyyy-mm-dd
    document_type TEXT NOT NULL,
    title         TEXT,
    page_count    INTEGER NOT NULL,
    ocr_pages     INTEGER NOT NULL DEFAULT 0,
    ingested_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_processed_source ON processed_files(source_file);

-- Cleaned text of every page; used to verify that quoted citations are verbatim.
CREATE TABLE IF NOT EXISTS pages (
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    text         TEXT NOT NULL,
    ocr          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (source_file, page_number)
);

CREATE TABLE IF NOT EXISTS votes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file     TEXT NOT NULL,
    page_number     INTEGER NOT NULL,
    meeting_date    TEXT,
    measure_id      TEXT NOT NULL,
    measure_summary TEXT NOT NULL,
    commissioner    TEXT NOT NULL,
    vote            TEXT NOT NULL CHECK (vote IN ('AYE','NAY','ABSTAIN','ABSENT')),
    action          TEXT NOT NULL DEFAULT '',   -- introduction | adoption | approval | ''
    roll_call_seq   INTEGER NOT NULL,
    measure_match   TEXT NOT NULL DEFAULT '',
    vote_basis      TEXT NOT NULL DEFAULT '',   -- certified_grid | transcript | minutes_summary | legal_notice
    UNIQUE (source_file, roll_call_seq, measure_id, commissioner)
);
CREATE INDEX IF NOT EXISTS ix_votes_measure ON votes(measure_id);
CREATE INDEX IF NOT EXISTS ix_votes_date ON votes(meeting_date);
CREATE INDEX IF NOT EXISTS ix_votes_commissioner ON votes(commissioner);

-- The answers the minutes record for votes whose signed form is on file. The votes table keeps the form's row; this
-- keeps the answer as spoken (or as the typed minutes give it) with its own page, so that both can be cited.
CREATE TABLE IF NOT EXISTS spoken_votes (
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    meeting_date  TEXT,
    measure_id    TEXT NOT NULL,
    roll_call_seq INTEGER NOT NULL,
    commissioner  TEXT NOT NULL,
    vote          TEXT NOT NULL CHECK (vote IN ('AYE','NAY','ABSTAIN','ABSENT')),
    action        TEXT NOT NULL DEFAULT '',
    vote_basis    TEXT NOT NULL DEFAULT '',   -- transcript | minutes_summary
    UNIQUE (source_file, roll_call_seq, measure_id, commissioner)
);
CREATE INDEX IF NOT EXISTS ix_spoken_measure ON spoken_votes(measure_id, meeting_date);

-- What was said and written at each NAY and ABSTAIN (boc_words.py).
CREATE TABLE IF NOT EXISTS vote_words (
    meeting_date  TEXT NOT NULL,
    measure_id    TEXT NOT NULL,
    commissioner  TEXT NOT NULL,
    vote          TEXT NOT NULL CHECK (vote IN ('NAY', 'ABSTAIN')),
    kind          TEXT NOT NULL CHECK (kind IN ('answer', 'said before', 'said to the member', 'minutes', 'form')),
    speaker       TEXT NOT NULL,
    words         TEXT NOT NULL,
    reason        INTEGER NOT NULL DEFAULT 0,  -- 1: the words say why
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    UNIQUE (meeting_date, measure_id, commissioner, kind, source_file, page_number, words)
);
CREATE INDEX IF NOT EXISTS ix_vote_words ON vote_words(meeting_date, measure_id, commissioner);

-- Roll-call responses that could not be normalized, and conflicts between sources.
-- Nothing here is ever guessed into the votes table.
CREATE TABLE IF NOT EXISTS vote_exceptions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    meeting_date  TEXT,
    measure_id    TEXT,
    commissioner  TEXT,
    raw_text      TEXT NOT NULL,
    reason        TEXT NOT NULL,     -- see SCHEMA_FOR_PROMPT for the full list of reasons
    basis         TEXT NOT NULL DEFAULT ''   -- certified_grid | minutes | legal_notice: which reader raised it
);
CREATE INDEX IF NOT EXISTS ix_vote_exc_date ON vote_exceptions(meeting_date);

-- Items listed on agendas (resolutions and ordinances), used to identify measures.
CREATE TABLE IF NOT EXISTS agenda_items (
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    meeting_date TEXT,
    measure_id   TEXT NOT NULL,     -- e.g. 'RES 275-26' or 'ORD 3626'
    item_type    TEXT NOT NULL,     -- resolution | ordinance_intro | ordinance_adopt
    sponsor      TEXT,
    description  TEXT NOT NULL,
    PRIMARY KEY (source_file, measure_id, item_type)
);

-- a posted file whose text repeats another posted file (see boc_dedupe.py); counted and searched once
CREATE TABLE IF NOT EXISTS document_copies (
    source_file TEXT PRIMARY KEY,
    same_as     TEXT NOT NULL,
    similarity  REAL NOT NULL,
    rule        TEXT NOT NULL
);

-- pages of one meeting's transcript that are an earlier meeting's transcript again (see boc_dedupe.py); nothing is read from them
CREATE TABLE IF NOT EXISTS repeated_pages (
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    same_as     TEXT NOT NULL,
    same_page   INTEGER NOT NULL,
    similarity  REAL NOT NULL,
    PRIMARY KEY (source_file, page_number)
);
"""

# Schema text given to the LLM when it writes SQL.
SCHEMA_FOR_PROMPT = """
votes(source_file TEXT, page_number INT, meeting_date TEXT 'YYYY-MM-DD', measure_id TEXT,
      measure_summary TEXT, commissioner TEXT, vote TEXT, action TEXT, roll_call_seq INT,
      measure_match TEXT, vote_basis TEXT)
  -- one row per commissioner per roll call. vote is exactly one of 'AYE','NAY','ABSTAIN','ABSENT'.
  -- commissioner is the UPPERCASE surname: 'EVANS','TUCCI','SCARPELLI','PETRACCO','KELLY','ROGERS',
  --   'COCCHIOLA','ORECHIO'. 'SCARPELLI' is Peter C. Scarpelli before 2008-05-20 and Joseph P. Scarpelli
  --   from 2008-05-20 (see member_terms).
  -- meeting_date is the day the vote was CAST. Court-reporter files bundle continued sittings (e.g. the
  --   2018-12-18 file also holds the 2018-12-20 continued meeting); each vote carries its own sitting's date.
  -- vote_basis (strongest first): 'certified_grid' (X marked on the clerk-certified Record of Vote),
  --   'transcript' (the member's own spoken response in the court-reporter transcript), or
  --   'minutes_summary' (typed minutes 2008-2012: e.g. 'All ayes on a roll call vote. Commissioner Evans
  --   "NAY"'; AYE is derived from 'All ayes' + the attendance roll call), or 'legal_notice' (the roll call the Clerk's
  --   published notice of an ordinance's final adoption prints; stored only where no minutes or signed form of that
  --   vote is online, so say that it comes from the notice).
  -- action: 'introduction' (ordinance first reading), 'adoption' (ordinance final passage, or a resolution
  --   adopted), 'approval' (minutes, bills, etc.), 'tabled', or ''.
  -- measure_id formats: 'RES 275-26' (resolution number-yy; letters allowed: 'RES 91A-08'), 'ORD 3626'
  --   (ordinance), 'HEARING ORD 3626' (motion to open/close the public hearing on that ordinance; NOT a vote
  --   on the ordinance itself), 'AMEND ORD 3414' (motion to amend the ordinance before the final vote),
  --   'READING ORD 3626' (motion on reading by title), 'BUDGET HEARING', 'MINUTES', 'BILLS',
  --   'COMMUNICATIONS', 'REPORTS', 'ADJOURN', 'CONTINUE MEETING' (motion to go on at a later sitting),
  --   'EXEC SESSION', 'PUBLIC COMMENT' (the residents' comment period), 'PUBLIC HEARING' (motion to open or
  --   close a hearing whose subject was not identified: an ordinance whose number was not recognised, the
  --   budget, a grant application), 'OTHER', or
  --   'UNIDENTIFIED <date>#<seq>' when the measure could not be identified with certainty
  --   (measure_summary then quotes what was read before the vote).
  -- measure_match: 'certified_record' (number printed on the certified form; authoritative), 'spoken'
  --   (number read aloud), 'spoken_not_on_agenda', 'agenda_match' (matched to the agenda text),
  --   'text_match' (the reading matched the resolution's own text in the packet), 'ordinance_file_match' (the
  --   title read matched an ordinance the agenda does not list, whose own file names that day for its
  --   introduction or adoption), 'after_hearing' (a bare motion right after the ordinance's hearing closed),
  --   'only_one_left' (the one ordinance on the agenda not voted on otherwise, for the one unnamed hearing and
  --   vote), 'read_by_hand' (tied to its measure by reading the page: reference/roll_call_labels.csv says why),
  --   'minutes_record' (number printed in typed minutes), 'printed_in_notice', 'procedural', or 'unidentified'.
  -- Each roll call is recorded once: a transcript roll call is not stored when a certified record exists
  --   for the same meeting_date + measure_id (a disagreement is logged as a source_conflict exception).
  -- 'MOTION <date>': a motion the Board voted on that had no resolution number (measure_summary says what it was).
  -- A resolution number can be printed on two different measures (e.g. 'RES 264-12' on Oct 2 and Nov 8,
  --   2012): always group by (meeting_date, measure_id), never by measure_id alone.
spoken_votes(source_file TEXT, page_number INT, meeting_date TEXT, measure_id TEXT, roll_call_seq INT, commissioner TEXT,
      vote TEXT, action TEXT, vote_basis TEXT 'transcript'|'minutes_summary')
  -- the same votes as the minutes record them, for measures whose signed form is on file (votes has the form's row).
  --   Use it to cite the page of the minutes where a member answered. NEVER add it to votes in a count or tally.
vote_words(meeting_date TEXT, measure_id TEXT, commissioner TEXT, vote TEXT 'NAY'|'ABSTAIN', kind TEXT, speaker TEXT,
      words TEXT, reason INT, source_file TEXT, page_number INT)
  -- WHY a member abstained or voted against, where the record says: verbatim words. kind: 'answer' (the member's
  --   answer to the roll call), 'said before' (the member, earlier at the meeting), 'said to the member' (somebody else,
  --   e.g. 'You have to abstain to that'), 'minutes' (the clerk's sentence in typed minutes), 'form' (typed on the
  --   signed form). reason = 1 when the words give a reason. No row, or only 'I abstain.': the records online give no
  --   reason; say so, and never supply one.
vote_exceptions(source_file TEXT, page_number INT, meeting_date TEXT, measure_id TEXT,
      commissioner TEXT, raw_text TEXT, reason TEXT, basis TEXT 'certified_grid'|'minutes'|'legal_notice')
  -- what could NOT be normalized into votes, and conflicts between sources. Never counted in votes.
  --   Use it to say a vote is uncertain or unrecorded instead of guessing.
  -- reason: 'unrecognized_response', 'no_response', 'speaker_mismatch' (reply labeled with a different
  --   member than the one called), 'not_recorded' (member present but no response captured),
  --   'partial_abstention' (the member voted AYE/NAY on the measure, which IS in votes, but abstained on
  --   part of it; raw_text is the member's words, e.g. 'Aye, with the exception of Item Number 25-00890,
  --   which I abstain on.' -- for bill lists, item numbers are bill-list PO numbers),
  --   'partial_exception' (as partial_abstention, but the member excepted part of the measure without
  --   saying how: 'With the exception of December 20th, aye.'), 'partial_nay' (AYE on the measure, but NO on the part
  --   named: 'Yes, on all but Purchase Order 1300. I vote no on that.'; include these when asked who voted no),
  --   'vote_corrected' (the member answered, was queried or caught the slip, and answered differently; the
  --   corrected answer is in votes and raw_text quotes both answers), 'superseded_by_revote' (the Board took the
  --   roll call again; the first answers, quoted here, no longer stand and the revote is in votes),
  --   'source_conflict' (two records of the vote disagree: transcript, signed form or the Clerk's notice; raw_text
  --   shows both), 'notice_only' (the transcript records no answer from this member; the Clerk's adoption notice
  --   prints the one quoted), 'clerk_note' (what the
  --   clerk typed beside the member's mark on the signed form: 'ABSTAINED DUE TO CONFLICT', 'Via Phone',
  --   'Exited at 7:50 PM', 'Stepped Away'; quote it when asked why a member abstained or was absent),
  --   'superseded_by_revote' (an answer given before the vote was stopped and taken again), 'grid_unreadable',
  --   'grid_blank' (certified form posted with no marks), 'grid_incomplete' (form filled in for one member only and
  --   posted before the vote was certified: 'ABSTAIN' typed for the member it appoints, 2024-05-21; it shows how no
  --   one voted, so say the vote is not online), 'grid_unassigned' (grid whose number could not be
  --   read), 'grid_number_unconfirmed', 'grid_column_ambiguous', 'grid_column_blank',
  --   'grid_column_unidentified', 'grid_column_missing' (the form has no column for a member who sat that day),
  --   'grid_of_older_form' (the vote table is left over from another year's resolution, its member names included, and
  --   is not this one's vote), 'form_peculiar' (what is odd on the paper of a form read by eye: a name printed twice,
  --   marks typed off their boxes), 'grid_conflict' (two copies of a form disagree),
  --   'duplicate_measure_number' (same number used at two meetings), 'number_conflict',
  --   'certification_date_conflict' (certification line names a date that is not a meeting),
  --   'summary_unattributed' (typed minutes give an outcome without saying who voted how),
  --   'attendance_uncertain', 'unknown_member'.
agenda_items(source_file TEXT, page_number INT, meeting_date TEXT, measure_id TEXT,
      item_type TEXT 'resolution'|'ordinance_intro'|'ordinance_adopt', sponsor TEXT, description TEXT)
  -- what was SCHEDULED: an agenda item is not proof the measure passed (check votes).
ordinance_headers(ord_no TEXT '3407', source_file TEXT, page_number INT, file_kind TEXT 'intro'|'adopt'|'',
      introduced_by TEXT, introduced_on TEXT, published_intro TEXT, public_hearing TEXT, adopted_on TEXT,
      published_final TEXT, title TEXT, header_text TEXT)
  -- the header block printed on each posted ordinance PDF (2016 onward). In an 'intro' copy the hearing
  --   and second publication dates are only SCHEDULED; adopted_on is set only from an 'adopt' copy (the
  --   hearing date, or the separate '/ADOPTED <date>' the header gives). header_text is verbatim: quote it.
  --   Before 2016 use agenda_items + votes. Pass/fail: count the votes. A bond ordinance needs "the recorded
  --   affirmative votes of at least 2/3 of the full membership of the governing body" (N.J.S.A. 40A:2-17(b)):
  --   4 of the 5 commissioners, however many are present.
member_terms(member_key TEXT, person TEXT, start_date TEXT, end_date TEXT, source_file TEXT, page_number INT,
      quote TEXT)
  -- who sat on the Board and when (one row per supporting quote). start_date NULL: before the 2008
  --   records; end_date NULL: serving on the latest record; end_date is the first day NOT serving.
member_offices(office TEXT 'Mayor'|'Director of Public Affairs'|'Director of Revenue and Finance'|
      'Director of Public Safety'|'Director of Public Works'|'Director of Parks and Public Property',
      member_key TEXT, person TEXT, start_date TEXT, end_date TEXT, source_file TEXT, page_number INT,
      quote TEXT, note TEXT)
  -- the Mayor and the five department heads, from the appointing resolutions (2008-2024). A day D is in
  --   an office when start_date <= D AND (end_date IS NULL OR D < end_date). Rows whose note says 'first seen
  --   in the online record' start on the earliest online page naming the office; the office began earlier.
member_history(member_key TEXT, person TEXT, said_on TEXT, speaker TEXT, source_file TEXT, page_number INT, quote TEXT)
  -- what was said on the record about a member's service before the online records begin (e.g. years of
  --   service, former Mayor). Evidence that it was said, by whom and when; quote it, do not extend it.
document_copies(source_file TEXT, same_as TEXT, similarity REAL, rule TEXT 'identical_text'|'same_packet_ocr')
  -- a posted file that repeats another posted file (re-posted packet, an 'Adopt' file identical to the 'Intro'
  --   file). Its votes, agenda items and chunks are not counted again; an 'Adopt' copy that repeats the
  --   'Intro' text is not evidence of adoption.
repeated_pages(source_file TEXT, page_number INT, same_as TEXT, same_page INT, similarity REAL)
  -- pages of a posted transcript that are an EARLIER meeting's transcript again (the 2013-08-06 file, p.30-61, is the
  --   2013-04-25 transcript). Nothing on such a page was said or voted at the later meeting: never quote it for that date.
ordinance_notices(source_file TEXT, page_number INT, ord_no TEXT '3627', printed_no TEXT, step TEXT 'introduction'|'adoption',
      meeting_date TEXT, hearing_date TEXT, posted_in TEXT, posted_on TEXT, title TEXT, words TEXT, votes TEXT, vote_page INT,
      bound INT, note TEXT)
  -- the Clerk's published legal notices of ordinances (2021 on, plus the copies bound in the 2011-2014 minutes,
  --   bound = 1). words is the notice's own statement: quote it. votes is the roll call an adoption notice prints.
  --   note says so when the notice misprints a number or a date.
contract_notices(source_file TEXT, page_number INT, measure_id TEXT 'RES 363-26', printed_id TEXT, meeting_date TEXT,
      kind TEXT 'contract'|'change order'|'extension'|'amendment'|'agreement'|'sale'|'resolution', process TEXT
      'fair and open'|'non-fair and open'|'cooperative'|'emergency'|'', award_type TEXT, awarded_to TEXT, term TEXT, work TEXT,
      amount_words TEXT, amount REAL, original_measure TEXT, order_no INT, posted_in TEXT, posted_on TEXT, note TEXT)
  -- contracts, extensions, agreements and change orders as the Clerk advertised them (2021 on). amount is NULL when the
  --   notice prints a rate, several figures or none. Not every contract of those years has a notice on file, so never
  --   read a missing row as 'not awarded' or 'not advertised'.
meetings(meeting_key TEXT, source TEXT, meeting_date TEXT, title TEXT, cancelled INT, location TEXT, doc_count INT)
  -- every Board meeting listed on the Township portal/archive (including special meetings).
media_links(url TEXT, source TEXT, meeting_date TEXT, meeting_id TEXT, kind TEXT 'video'|..., title TEXT)
media_recordings(url TEXT, meeting_date TEXT, kind TEXT, title TEXT, source_file TEXT, status TEXT, error TEXT,
        duration_s REAL, backend TEXT, transcribed_at TEXT)
  -- one row per recording the sync tried. status transcribed | failed | skipped_duplicate_video | skipped_no_backend.
  -- source_file is the transcript document (pages, chunks). The audio itself is not kept.
media_segments(source_file TEXT, seq INT, url TEXT, meeting_date TEXT, start_ms INT, end_ms INT, timestamp TEXT,
        speaker TEXT, speaker_basis TEXT 'unknown'|'automatic'|'self_named'|'minutes', text TEXT)
  -- one spoken segment. timestamp is HH:MM:SS from the start of the recording. A quote must be copied from text.
  -- speaker_basis unknown or automatic means the name is not confirmed; self_named or minutes means it is.
law_citations(source_file TEXT, page_number INT, meeting_date TEXT, measure_id TEXT, citation TEXT,
      normalized TEXT, title_key TEXT, quote TEXT)
  -- every statute a Board document cites; normalized like 'N.J.S.A. 40A:11-5', title_key 'N.J.S.A. 40A:11'.
law_sections(citation TEXT, corpus TEXT 'NJSA'|'NJCONST'|'NJAC'|'LFB', title_no TEXT, title_name TEXT, chapter TEXT,
      section TEXT, heading TEXT, text TEXT, history_note TEXT, relevance TEXT, version TEXT)
  -- official statute sections ('N.J.S.A. 10:4-12', section '10:4-12', chapter '10:4'), constitution paragraphs, the
  --   State's rules for municipalities (corpus 'NJAC': 'N.J.A.C. 5:30-11.3', section '5:30-11.3') and the Local
  --   Finance Board's published ethics opinions (corpus 'LFB': 'Local Finance Board Advisory Opinion 07-009'; heading
  --   is the question put to it, history_note its answer, title_name the topic; names removed, not about Nutley).
  --   relevance: 'cited' (a Board document cites it), 'core', 'chapter_cited', 'general'.
law_history(first_section TEXT, last_section TEXT, origin TEXT, text TEXT)
  -- Legislative Counsel's table: the session laws that enacted/amended/repealed each section.
law_changes(citation TEXT, change TEXT 'added'|'amended'|'removed', old_text TEXT, new_text TEXT,
      old_version TEXT, new_version TEXT, detected_at TEXT)
law_sources(bundle TEXT, url TEXT, sha256 TEXT, version TEXT, units INT, fetched_at TEXT)
processed_files(sha256 TEXT, source_file TEXT, source_url TEXT, meeting_date TEXT,
      document_type TEXT 'agenda'|'minutes'|'ordinance'|'resolution'|'proclamation'|'other',
      title TEXT, page_count INT, ocr_pages INT, ingested_at TEXT, doc_format TEXT 'transcript'|'text')
payments(source_file TEXT, page_number INT, line_no INT, meeting_date TEXT, po_number TEXT, vendor TEXT,
      vendor_key TEXT, amount REAL, public_affairs REAL, revenue_finance REAL, public_safety REAL, public_works REAL,
      parks_property REAL, water_sewer_utility REAL, check_note TEXT, raw_line TEXT)
  -- one row per payment line on a bill list the Board approved ('Move the bills.'): purchase order, vendor as
  --   printed, line total and the department columns. Group a vendor's spellings with vendor_key (letters and
  --   digits only, e.g. '777NUTLEYLLC'). raw_line is the line word for word. Bill lists start in 2016.
  -- check_note 'pulled: ...' or 'corrected: ...' marks a line the Board took off the list or corrected at a meeting:
  --   amount is then what stood after it (0 for a pulled item) and raw_line what the list prints.
  -- A total is only as good as its list: JOIN bill_lists USING (source_file) and say when status is not
  --   'reconciled' (2016-2018 scans whose OCR splits vendors from amounts).
bill_lists(source_file TEXT, meeting_date TEXT, list_date TEXT, line_count INT, parsed_total REAL,
      stated_total REAL, status TEXT 'reconciled'|'unreconciled'|'no_stated_total', regular_payroll REAL,
      overtime_payroll REAL, total_payroll REAL, grand_total REAL, ocr INT, total_note TEXT)
  -- one row per bill list; stated_total is the list's own 'BILL LIST DEPARTMENT TOTALS' figure (bills only);
  --   grand_total adds payroll.
change_orders(measure_id TEXT, meeting_date TEXT, contractor TEXT, contractor_family TEXT, purpose TEXT, professional INT,
      order_no TEXT, change_amount REAL, award_measure TEXT, original_amount REAL, earlier_orders REAL, new_total REAL,
      percent_this_order REAL, percent_of_original REAL, list_year INT, list_original REAL, after_term TEXT,
      replaced_by TEXT, approval TEXT, note TEXT, quote TEXT, source_file TEXT, page_number INT)
  -- one row per resolution that changed a contract's price. percent_of_original is the RUNNING total of all change
  --   orders on that contract in percent of its original price (NULL when a figure is not online). professional = 1:
  --   law, engineering, planning or other consulting, which the State's 20 percent limit does not cover. list_year:
  --   the yearly list in the Township's budget that has it (NULL: on none). Leave out rows with replaced_by set.
change_order_lists(list_year INT, contractor TEXT, project TEXT, order_no TEXT, measure_id TEXT, change_amount REAL,
      original_amount REAL, earlier_orders REAL, adjusted_total REAL, percent_printed REAL, source_file TEXT, page_number INT)
change_order_list_pages(list_year INT, rows_listed INT, state TEXT 'lists change orders'|'blank'|'says: See attached File',
      box TEXT 'ticked'|'not ticked', source_file TEXT, page_number INT)
  -- the "Annual List of Change Orders" form each budget carries for the year before; the box says there were none.
bid_actions(measure_id TEXT, meeting_date TEXT, kind TEXT 'one bidder'|'one bidder, rejected'|'rejected'|'re-advertised'|
      'time to award expired', what TEXT, subject TEXT, firm TEXT, amount REAL, reason TEXT, quote TEXT, source_file TEXT,
      page_number INT, said TEXT, said_file TEXT, said_page INT, approval TEXT)
  -- bids or proposals the Board rejected, and awards whose papers say only one came in (a minimum: few say how many).
campaign_finance(member_key TEXT, person TEXT, elec_name TEXT, election_year INT, election TEXT, jurisdiction TEXT,
      office TEXT, party TEXT, elec_eid TEXT, total_contributions REAL, total_expenses REAL, filings INT,
      first_filing TEXT, last_filing TEXT, source_file TEXT, page_number INT, quote TEXT)
campaign_filings(member_key TEXT, election TEXT, elec_eid TEXT, row_no INT, date_received TEXT, report_type TEXT,
      period TEXT, amendment TEXT, source_file TEXT, page_number INT)
campaign_contributions(source_file TEXT, row_number INT, member_key TEXT, recipient TEXT, elec_eid TEXT,
      election_year INT, location TEXT, is_individual INT, contributor TEXT, contributor_key TEXT, employer TEXT,
      employer_key TEXT, occupation TEXT, contributor_type TEXT, contribution_type TEXT, contribution_date TEXT,
      amount REAL)
  -- OUTSIDE RECORD: ELEC's itemized contributions (user-supplied export), one row per contribution; cite the
  --   spreadsheet row (row_number; it is also the "page" in pages). contributor_type 'MISC/ OTHER' rows are
  --   ELEC's lumped small (unitemized) contributions, not one giver.
campaign_vendor_matches(match_basis TEXT, name_key TEXT, contributor_names TEXT, member_key TEXT, contributions INT,
      contributed REAL, first_contribution TEXT, last_contribution TEXT, contribution_rows TEXT, individual INT,
      payee_names TEXT, payments INT, paid REAL, first_payment TEXT, last_payment TEXT, resolutions TEXT)
  -- a contributor (or the employer a contributor listed) whose NAME equals a bill-list payee's, or
  --   ('... (similar name)') begins with it or is begun by it. Say which kind of match a link rests on.
  -- OUTSIDE RECORD: NJ ELEC campaign-finance summaries (one row per member per election) and filing logs, from a
  --   document the USER supplied (document_type 'outside_record'). Not a Township record and not checked against
  --   ELEC: say "according to the ELEC summary the user supplied" whenever you use it. Totals are ELEC's online
  --   summary figures; $0.00 often means a paper filing, not no money. There are no individual donors here.
property_deals(deal, event_date, recorded, kind, seller, seller_signed_by, buyer, property, block_lot, price, measures,
        source_kind, source, page_number, quote, note, checked)
  -- who sold which property to whom, for how much. kind: township_buys | township_sells | township_releases (a street
  -- given up, no price) | earlier_sale (how the Township's seller had bought it) | private_sale (between private parties;
  -- the Board approved a plan, tax exemption or agreement for it) | lease (seller = landlord, buyer = tenant).
  -- event_date is the deed's date, YYYY, YYYY-MM or YYYY-MM-DD. measures lists the Board's 'ORD n;RES n-yy', join to
  -- votes.measure_id with instr(measures, measure_id). source_kind county_register and state_sales_file are OUTSIDE
  -- records: cite them as 'source' in words, never as a source_file.
deal_quotes(deal, said_on, speaker, about, source_file, page_number, quote, checked)
  -- what members and resolutions said about a deal, verbatim.
business_owners(business, deal, name, role, percent, as_of, source_kind, source, url, page_number, quote, note, checked)
  -- who owns or runs a business, exactly as one public record states it, on that date. name '' = the record names nobody.
  -- An officer, founder or manager is not necessarily an owner: repeat the role. source_kind company_statement and press
  -- are web pages (url). The same name in two rows is not proof of the same person unless the note says so.
licence_transfers(meeting_date, measure_id, licence_no, kind, seller, seller_trade_name, buyer, buyer_trade_name,
        premises, effective, source_file, page_number, quote, note, checked)
  -- liquor licences the Board let change hands; no price is stated; owners are in business_principals.
business_entities(entity_id, legal_name, normalized_name, entity_type, nj_dores_id, status, formation_date, registered_agent,
        primary_address, mailing_address, source_type)
  -- one row per business that deals with the Township or that an official disclosed.
business_principals(entity_id, person_or_parent_entity_name, role, ownership_pct, effective_date, source_file, page_number,
        verbatim_quote, document_type, principal_kind, principal_entity_id, basis, url, checked)
  -- who is behind a business. role: owner_10pct_plus | owner_under_10pct | owner_pct_not_stated | no_10pct_holder | officer |
  -- manager | registered_agent | dba_filer | liquor_licensee | deed_signatory | fds_business_interest | attorney | associated.
  -- Only the owner_ roles are owners. principal_entity_id joins to entity_id when a company owns the company. document_type is
  -- township_record or outside_record: always say which.
address_clusters(cluster_id, normalized_address, basis, member_name, member_kind, entity_id, source_file, page_number,
        document_type)
  -- addresses that two or more businesses share.
ownership_filings(entity_id, kind, filing_date, measure_id, source_file, page_number, verbatim_quote)
  -- ownership forms filed with the Township (land_use_form, land_use_form_blank, land_use_applicant) and resolutions that
  -- say a firm filed its certification (disclosure_certification).
people_names(name, last_name, person_key, capacity, detail, source_file, page_number, document_type, variant_of)
  -- everyone the records name, by role. From tables: commissioner | official | official's spouse | appointee | business
  -- principal | campaign donor | land-use lawyer or witness | party to a sale | property owner. Read from the documents' text:
  -- Township officer or employee | appointed by the Board | member of a Township board | secretary of a Township board | lawyer |
  -- engineer, planner or accountant | officer of a business or organisation | person with a title, employer not stated |
  -- named as land-use applicant | party to a lawsuit | paid by the Township | speaker at a public meeting | transcriber of the
  -- Board's meetings | candidate for commissioner | commissioner or mayor (roster since 1912). variant_of: person_key of the
  -- commoner name a misread or short form probably stands for. Use it for "where else does X appear". The same first and last
  -- name can be two people; a shared last name alone doesn't show a family tie.
vendor_totals(vendor, kind, sells, payments, paid, first_payment, last_payment, measure_id, source_file, page_number,
        quote, note, checked)
  -- the firms the Township paid most on the bill lists (2016 on), all spellings of a name together. kind: seller |
  -- property (the 777 Bloomfield purchase) | refund | lien (tax-lien buyers: not sales). Use it for "who does the
  -- Township buy from" and "how much was X paid"; for one bill list or a firm not listed here use payments.
appointments(post, person, appointed_by, start, ends, measure_id, meeting_date, ayes, nays, abstentions, source_file,
        page_number, quote, note, checked)
  -- who was put in which public post and by whom, 2008 on. ayes NULL = no recorded vote found.
recurring_names(name, kind, does, owners, payments, paid, measures, ayes, nays, abstentions, abstained, gifts, given,
        given_to, gift_rows)
  -- firms and nonprofits in several kinds of record: bill-list payments, the Board's votes on measures naming them, and
  -- ELEC gifts given in the firm's name or by people listing it as employer. An outright match on names.
named_person_gifts(person, basis, post, member_key, gift_date, amount, elec_employer, elec_town, sheet_row)
  -- ELEC gifts whose giver has the same name as an appointed official or a business owner. A name match only: say so, and
  -- give elec_employer, which may support or contradict it.
land_use_items(source_file, page_number, vote_no, meeting_date, matter_id, matter, kind, decision, tally, note)
land_use_votes(source_file, page_number, vote_no, meeting_date, member, answer)
  -- every recorded Planning Board vote since 2018. Join on source_file and vote_no.
land_use_appearances(matter_id, role, person, firm, source_file, page_number, quote, checked)
  -- who appeared for the applicant or the Township. Join land_use_items on matter_id.
zoning_entries(source_file, page_number, entry_no, meeting_date, outcome, yes, no, mover, seconder, recused, names)
  -- Zoning Board applications 2016 on: outcome and tally, not each member's answer. names = professionals named.
disclosure_statements(fds_id TEXT, year_of_service INT, filed_on TEXT, certified_on TEXT, filer TEXT, member_key TEXT,
        file_name TEXT, sha256 TEXT, page_start INT, page_end INT, spouse_name TEXT)
disclosure_positions(fds_id TEXT, line_no INT, entity TEXT, agency TEXT, position TEXT, term_expires TEXT, page_number INT)
disclosure_items(fds_id TEXT, section TEXT, line_no INT, name TEXT, whose TEXT, pct_own TEXT, none_reported INT,
        page_number INT, public_name TEXT)
  -- OUTSIDE RECORD: Financial Disclosure Statements (N.J.S.A. 40A:9-22.6). section A income over $2,000 | B fees |
  -- C gifts | D business interests | E real property (municipality). whose Self | Spouse | Joint | Dependent. A section A
  -- row with whose='Spouse' is the spouse's employer or income source. Cite file_name and page_number.
election_results(election_date TEXT, contest TEXT, candidate TEXT, member_key TEXT, votes INT, percent REAL, place INT,
        seated_after INT, quote TEXT)
  -- OUTSIDE RECORD: the Essex County Clerk's commissioner election results.
  -- JOINING Township and OUTSIDE tables is allowed: member_key equals votes.commissioner ('TUCCI'); firms match on names (payments.vendor_key = campaign_contributions.contributor_key or employer_key;
  -- disclosure_items.name LIKE part of payments.vendor), which is a match of names.
""".strip()


def connect(path: Path | None = None) -> sqlite3.Connection:
    """Read-write connection for ingestion code only (never handed to the LLM path)."""
    path = Path(path or get_settings().sqlite_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=120)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:  # WAL lets the downloader, the ingester and read-only queries run concurrently
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.OperationalError:
        pass
    conn.executescript(SCHEMA)
    from boc_payments import PAYMENTS_SCHEMA   # bill lists -> payments ledger
    conn.executescript(PAYMENTS_SCHEMA)
    from boc_campaign import CAMPAIGN_SCHEMA   # outside record: ELEC summaries the user supplied
    conn.executescript(CAMPAIGN_SCHEMA)
    from boc_notices import SCHEMA as NOTICES_SCHEMA   # the Clerk's legal notices of ordinances and contracts
    conn.executescript(NOTICES_SCHEMA)
    from boc_business import SCHEMA as BUSINESS_SCHEMA   # who sells to whom, and who owns the businesses
    conn.executescript(BUSINESS_SCHEMA)
    from boc_landuse import SCHEMA as LANDUSE_SCHEMA         # how the Planning and Zoning Boards decided
    conn.executescript(LANDUSE_SCHEMA)
    from boc_connections import SCHEMA as CONNECTIONS_SCHEMA  # appointments, recurring names, gifts by named people
    conn.executescript(CONNECTIONS_SCHEMA)
    from boc_ownership import SCHEMA as OWNERSHIP_SCHEMA      # businesses, the people behind them, everyone by name
    conn.executescript(OWNERSHIP_SCHEMA)
    from boc_media import SCHEMA as MEDIA_SCHEMA              # timestamped transcripts of meeting recordings
    conn.executescript(MEDIA_SCHEMA)
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after a database was first created."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(processed_files)")}
    if "doc_format" not in cols:
        conn.execute("ALTER TABLE processed_files ADD COLUMN doc_format TEXT")   # transcript | text
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'disclosure_items'").fetchone():
        from boc_disclosures import init_schema   # adds the columns a database saved before they existed lacks
        init_schema(conn)
    vcols = {r[1] for r in conn.execute("PRAGMA table_info(votes)")}
    if "action" not in vcols:
        conn.execute("ALTER TABLE votes ADD COLUMN action TEXT NOT NULL DEFAULT ''")
    if "vote_basis" not in vcols:
        conn.execute("ALTER TABLE votes ADD COLUMN vote_basis TEXT NOT NULL DEFAULT ''")
    conn.execute("UPDATE votes SET vote_basis = CASE WHEN measure_match = 'certified_record' "
                 "THEN 'certified_grid' ELSE 'transcript' END WHERE vote_basis = ''")
    ecols = {r[1] for r in conn.execute("PRAGMA table_info(vote_exceptions)")}
    if "basis" not in ecols:
        conn.execute("ALTER TABLE vote_exceptions ADD COLUMN basis TEXT NOT NULL DEFAULT ''")
    conn.execute("UPDATE vote_exceptions SET basis = CASE WHEN reason LIKE 'grid%' OR reason IN "
                 "('certification_date_conflict', 'duplicate_measure_number') AND source_file IN "
                 "(SELECT source_file FROM processed_files WHERE document_type IN ('resolution', 'ordinance')) "
                 "THEN 'certified_grid' ELSE 'minutes' END WHERE basis = ''")
    conn.commit()


@contextmanager
def write_conn(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Read-only access
# ---------------------------------------------------------------------------

class ReadOnlyViolation(ValueError):
    """Raised when a query is not a single read-only SELECT."""


_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex|"
    r"analyze|begin|commit|rollback|savepoint|release)\b",
    re.IGNORECASE,
)


def _strip_sql_comments_and_strings(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"'(?:''|[^'])*'", "''", sql)
    return sql


def validate_select(sql: str) -> str:
    """Return a normalized SQL string, or raise ReadOnlyViolation."""
    cleaned = sql.strip().rstrip(";").strip()
    bare = _strip_sql_comments_and_strings(cleaned)
    if ";" in bare:
        raise ReadOnlyViolation("Only a single statement is allowed.")
    if not re.match(r"^\s*(select|with)\b", bare, re.IGNORECASE):
        raise ReadOnlyViolation("Only SELECT queries are allowed.")
    if _FORBIDDEN.search(bare):
        raise ReadOnlyViolation("Query contains a forbidden keyword.")
    return cleaned


_ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
# SQLITE_RECURSIVE exists on newer Python builds; allow recursive CTEs when present.
if hasattr(sqlite3, "SQLITE_RECURSIVE"):
    _ALLOWED_ACTIONS.add(sqlite3.SQLITE_RECURSIVE)


# FTS5 issues this read-only pragma internally on every full-text query. Allowed only as a
# bare read (no value); user SQL can never contain PRAGMA because validate_select() rejects it.
_READONLY_PRAGMAS = frozenset({"data_version"})


def _authorizer(action: int, arg1: Any = None, arg2: Any = None, *_: Any) -> int:
    if action in _ALLOWED_ACTIONS:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_PRAGMA and arg2 is None and str(arg1).lower() in _READONLY_PRAGMAS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def readonly_conn(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path or get_settings().sqlite_path)
    if not path.exists():
        connect(path).close()  # create schema once so reads don't fail on a fresh install
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    conn.set_authorizer(_authorizer)
    return conn


def run_readonly_select(
    sql: str, params: tuple[Any, ...] = (), path: Path | None = None, max_rows: int | None = None
) -> list[dict[str, Any]]:
    """Execute one validated SELECT on a read-only connection and return rows as dicts."""
    sql = validate_select(sql)
    if max_rows is None:
        max_rows = get_settings().max_sql_rows
    conn = readonly_conn(path)
    try:
        cur = conn.execute(sql, params)
        rows = cur.fetchall() if not max_rows else cur.fetchmany(max_rows)
        return [dict(r) for r in rows]
    except sqlite3.DatabaseError as e:
        if "not authorized" in str(e):
            raise ReadOnlyViolation(str(e)) from e
        raise
    finally:
        conn.close()


TOWNSHIP_RECORD = "official Township record"
# Tables that hold something other than a Township document. Anything not listed is read from Township files.
OUTSIDE_TABLES = {
    "campaign_finance": "ELEC campaign finance, supplied by the user",
    "campaign_filings": "ELEC campaign finance, supplied by the user",
    "campaign_contributions": "ELEC campaign finance, supplied by the user",
    "disclosure_files": "DCA financial disclosure statements, supplied by the user",
    "disclosure_statements": "DCA financial disclosure statements, supplied by the user",
    "disclosure_positions": "DCA financial disclosure statements, supplied by the user",
    "disclosure_items": "DCA financial disclosure statements, supplied by the user",
    "ownership_imports": "business-ownership exports, supplied by the user",
    "election_contests": "Essex County Clerk election results",
    "election_results": "Essex County Clerk election results",
    "law_sources": "State law", "law_sections": "State law", "law_history": "State law", "law_changes": "State law",
}
# Tables whose rows come from both; each row says which.
MIXED_TABLES = {
    "campaign_vendor_matches": "ELEC contributors matched to Township bill lists",
    "property_deals": "each row's source_kind says which",
    "business_owners": "each row's source_kind says which",
    "recurring_names": "Township payments and votes beside ELEC gifts",
    "named_person_gifts": "ELEC givers matched by name to officials and business owners",
    "business_entities": "each row's source_type says which",
    "business_principals": "each row's document_type says which",
    "address_clusters": "each row's document_type says which",
    "people_names": "each row's document_type says which",
}
_STATE_LAW = re.compile(r"^(?:N\.J\.S\.A\.|N\.J\.A\.C\.|N\.J\. Const|Local Finance Board)")


def citation_provenance(source_file: str) -> str:
    if source_file.startswith("outside_"):
        return "outside record (supplied by the user)"
    if _STATE_LAW.match(source_file):
        return "outside record (State law)"
    return TOWNSHIP_RECORD


def tables_read(sql: str, params: tuple[Any, ...] = (), path: Path | None = None) -> set[str]:
    """The tables a SELECT reads, as SQLite itself reports them (so aliases, joins and subqueries all count)."""
    sql = validate_select(sql)
    seen: set[str] = set()

    def note(action: int, arg1: Any = None, arg2: Any = None, *rest: Any) -> int:
        if action == sqlite3.SQLITE_READ and arg1:
            seen.add(str(arg1).lower())
        return _authorizer(action, arg1, arg2, *rest)

    conn = readonly_conn(path)
    try:
        conn.set_authorizer(note)
        conn.execute("EXPLAIN " + sql, params).fetchall()
    finally:
        conn.close()
    return seen


def sql_provenance(sql: str, params: tuple[Any, ...] = (), rows: list[dict[str, Any]] | None = None,
                   path: Path | None = None) -> str:
    """'official Township record', 'outside record (...)', or both for a join of the two."""
    tables = tables_read(sql, params, path)
    outside = {OUTSIDE_TABLES[t] for t in tables if t in OUTSIDE_TABLES}
    mixed = {MIXED_TABLES[t] for t in tables if t in MIXED_TABLES}
    # pages and chunks hold every document, so there the row's own file name decides
    for row in rows or []:
        for v in row.values():
            if isinstance(v, str) and v.startswith("outside_"):
                outside.add("supplied by the user")
            elif isinstance(v, str) and len(v) < 80 and _STATE_LAW.match(v):
                outside.add("State law")
    township = tables - set(OUTSIDE_TABLES) - set(MIXED_TABLES)
    parts = [TOWNSHIP_RECORD + (f" ({', '.join(sorted(township))})" if outside or mixed else "")] if township else []
    if outside:
        parts.append(f"outside record ({'; '.join(sorted(outside))})")
    if mixed:
        parts.append(f"Township and outside records ({'; '.join(sorted(mixed))})")
    return " + ".join(parts) or TOWNSHIP_RECORD


def get_page_text(source_file: str, page_number: int, path: Path | None = None) -> str | None:
    rows = run_readonly_select(
        "SELECT text FROM pages WHERE source_file = ? AND page_number = ?",
        (source_file, page_number),
        path=path,
    )
    return rows[0]["text"] if rows else None
