# Database schema

`data/boc.sqlite3`. Written by `python boc_schema_doc.py` from the live database; don't edit it by hand.

**Provenance.** Each table holds official Township records, outside records, or both. Queries may join them, and every answer shows the label. *Outside record* means the row doesn't come from a Township document. A name that matches across two records isn't proof that both mean the same person or firm.

**Reading.** The agent opens the database read-only and runs only `SELECT`.

**Adding tables.** Use `CREATE TABLE IF NOT EXISTS`. Give each fact a `source_file`, a `page_number` and its words.


## Documents and text


### `processed_files`

One row per ingested file, by SHA-256, so no file is read twice. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `sha256` | TEXT, key |  |
| `source_file` | TEXT |  |
| `source_url` | TEXT |  |
| `meeting_date` | TEXT | ISO yyyy-mm-dd |
| `document_type` | TEXT |  |
| `title` | TEXT |  |
| `page_count` | INTEGER |  |
| `ocr_pages` | INTEGER |  |
| `ingested_at` | TEXT |  |
| `doc_format` | TEXT |  |

### `pages`

The text of each page (for a spreadsheet, each row). Every citation points here. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `text` | TEXT |  |
| `ocr` | INTEGER |  |

### `chunks`

Passages of the pages for search. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `chunk_id` | TEXT, key |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `page_end` | INTEGER |  |
| `meeting_date` | TEXT |  |
| `document_type` | TEXT |  |
| `section` | TEXT |  |
| `measure_id` | TEXT |  |
| `text` | TEXT |  |
| `embedded` | INTEGER |  |

### `chunks_fts`

Keyword index over `chunks`. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `text` | any |  |
| `chunk_id` | any |  |

### `chunk_tombstones`

Passages to delete from the vector store. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `chunk_id` | TEXT, key |  |

### `fts_state`

State of the keyword index. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `key` | TEXT, key |  |
| `value` | TEXT |  |

### `remote_documents`

Files listed on the Township's website. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `source` | TEXT | portal \| archive |
| `meeting_date` | TEXT |  |
| `meeting_id` | TEXT |  |
| `meeting_title` | TEXT |  |
| `doc_type` | TEXT |  |
| `title` | TEXT |  |
| `local_file` | TEXT | file name under data/pdfs (shared by duplicates) |
| `sha256` | TEXT |  |
| `status` | TEXT | pending \| downloaded \| duplicate \| failed \| not_pdf |
| `error` | TEXT |  |
| `discovered_at` | TEXT |  |
| `fetched_at` | TEXT |  |

### `document_versions`

A posted file that was later replaced. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `sha256` | TEXT, key |  |
| `local_file` | TEXT |  |
| `fetched_at` | TEXT |  |
| `superseded` | INTEGER |  |

### `document_copies`

Files that repeat another file. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `same_as` | TEXT |  |
| `similarity` | REAL |  |
| `rule` | TEXT |  |

### `repeated_pages`

Transcript pages that repeat another meeting's transcript. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `same_as` | TEXT |  |
| `same_page` | INTEGER |  |
| `similarity` | REAL |  |

### `media_links`

Meeting video links. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `source` | TEXT |  |
| `meeting_date` | TEXT |  |
| `meeting_id` | TEXT |  |
| `kind` | TEXT | audio \| video |
| `title` | TEXT |  |

### `media_recordings`

Download and transcription status of each recording. The audio is not kept. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `meeting_date` | TEXT |  |
| `kind` | TEXT |  |
| `title` | TEXT |  |
| `source_file` | TEXT |  |
| `status` | TEXT |  |
| `error` | TEXT |  |
| `sha256` | TEXT |  |
| `duration_s` | REAL |  |
| `backend` | TEXT |  |
| `transcribed_at` | TEXT |  |

### `media_segments`

Timestamped transcript segments. A quote is copied from text; timestamp is the offset in the recording. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `seq` | INTEGER, key |  |
| `url` | TEXT |  |
| `meeting_date` | TEXT |  |
| `start_ms` | INTEGER |  |
| `end_ms` | INTEGER |  |
| `timestamp` | TEXT |  |
| `speaker` | TEXT |  |
| `speaker_basis` | TEXT |  |
| `text` | TEXT |  |

### `kb_meta`

Versions of the derived data. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `key` | TEXT, key |  |
| `value` | TEXT |  |

### `township_pages`

Pages of the Township's website. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `title` | TEXT |  |
| `source_file` | TEXT | the stored document (NULL for a duplicate) |
| `sha256` | TEXT |  |
| `duplicate_of` | TEXT | the url of the stored page with the same text |
| `links` | TEXT | the documents the page links to, one per line |
| `retrieved_on` | TEXT |  |

### `township_page_html`

Raw copies of two of those pages. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `url` | TEXT, key |  |
| `html` | TEXT |  |

### `township_news`

The Township's news releases. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `post_id` | INTEGER, key |  |
| `url` | TEXT |  |
| `title` | TEXT |  |
| `published_on` | TEXT | ISO date of the post's 'Published on' line |
| `source_file` | TEXT | the stored document (NULL for a duplicate) |
| `sha256` | TEXT |  |
| `duplicate_of` | INTEGER | the stored post with the same text |
| `board_related` | INTEGER | names the Board, a commissioner's office, a measure or Board business |
| `links` | TEXT | the documents and pages the post links to, one per line |
| `retrieved_on` | TEXT |  |

## Meetings, measures and votes


### `meetings`

Meeting dates. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `meeting_key` | TEXT, key | portal:<id> or archive:<date> |
| `source` | TEXT |  |
| `meeting_date` | TEXT |  |
| `title` | TEXT |  |
| `cancelled` | INTEGER |  |
| `location` | TEXT |  |
| `doc_count` | INTEGER |  |

### `board_meetings`

The Board's meetings and which papers are online. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `meeting_key` | TEXT, key | '<board code>:<portal id>' |
| `board` | TEXT | 'Zoning Board of Adjustment', ... |
| `meeting_date` | TEXT |  |
| `title` | TEXT |  |
| `cancelled` | INTEGER |  |
| `doc_count` | INTEGER |  |
| `audio_count` | INTEGER |  |

### `agenda_items`

Numbered items on each agenda. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT, key | e.g. 'RES 275-26' or 'ORD 3626' |
| `item_type` | TEXT, key | resolution \| ordinance_intro \| ordinance_adopt |
| `sponsor` | TEXT |  |
| `description` | TEXT |  |

### `ordinance_headers`

Ordinances with their introduction, hearing and adoption dates. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `ord_no` | TEXT, key | '3407' |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `file_kind` | TEXT | intro \| adopt \| '' |
| `introduced_by` | TEXT |  |
| `introduced_on` | TEXT |  |
| `published_intro` | TEXT |  |
| `public_hearing` | TEXT | scheduled in an intro copy; held in an adopt copy |
| `adopted_on` | TEXT | adopt copies only |
| `published_final` | TEXT |  |
| `title` | TEXT |  |
| `header_text` | TEXT | verbatim header lines (quote these) |

### `ordinance_notices`

The Clerk's legal notices of ordinances. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key | the page the ordinance's number is printed on |
| `ord_no` | TEXT, key | the ordinance the notice is about |
| `printed_no` | TEXT | the number the notice prints (differs from ord_no only where it misprints it) |
| `step` | TEXT, key | introduction \| adoption |
| `meeting_date` | TEXT | the meeting the notice says it was introduced or adopted at |
| `hearing_date` | TEXT | introduction notices: the date set for the public hearing |
| `posted_in` | TEXT | 'Nutley Sun' \| 'Township website' \| '' |
| `posted_on` | TEXT |  |
| `title` | TEXT |  |
| `words` | TEXT | the notice's own statement, verbatim |
| `votes` | TEXT | adoption notices: the roll call it prints, 'EVANS AYE, TUCCI ABSENT, ...' |
| `vote_page` | INTEGER | the page that roll call is on |
| `bound` | INTEGER | 1 = the copy bound in the meeting's minutes (2010-2015) |
| `note` | TEXT |  |

### `votes`

The vote ledger: one row per commissioner per roll call. `vote` is AYE, NAY, ABSTAIN or ABSENT. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `id` | INTEGER, key |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `measure_summary` | TEXT |  |
| `commissioner` | TEXT |  |
| `vote` | TEXT |  |
| `action` | TEXT | introduction \| adoption \| approval \| '' |
| `roll_call_seq` | INTEGER |  |
| `measure_match` | TEXT |  |
| `vote_basis` | TEXT |  |

### `spoken_votes`

Votes as read from transcripts, before they are settled against signed forms. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `roll_call_seq` | INTEGER |  |
| `commissioner` | TEXT |  |
| `vote` | TEXT |  |
| `action` | TEXT |  |
| `vote_basis` | TEXT | transcript \| minutes_summary |

### `vote_exceptions`

Doubts and partial abstentions attached to a vote. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `id` | INTEGER, key |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `commissioner` | TEXT |  |
| `raw_text` | TEXT |  |
| `reason` | TEXT | unrecognized_response \| no_response \| source_conflict \| grid_unreadable |
| `basis` | TEXT |  |

### `vote_words`

What was said at an abstention or a vote against. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `commissioner` | TEXT |  |
| `vote` | TEXT |  |
| `kind` | TEXT |  |
| `speaker` | TEXT |  |
| `words` | TEXT |  |
| `reason` | INTEGER | 1: the words say why |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |

## People on the Board and in office


### `member_terms`

Each commissioner's time on the Board. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `member_key` | TEXT | surname as in votes.commissioner |
| `person` | TEXT |  |
| `start_date` | TEXT | NULL: before the first record (2008) |
| `end_date` | TEXT | first day no longer serving; NULL: serving on the latest record |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |

### `member_offices`

Departments and Mayor's terms. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `office` | TEXT | 'Mayor' \| 'Director of Public Safety' \| ... |
| `member_key` | TEXT |  |
| `person` | TEXT |  |
| `start_date` | TEXT |  |
| `end_date` | TEXT | first day the next holder took office; NULL: holds it on the latest record |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `note` | TEXT |  |

### `member_history`

Earlier service, as said at meetings. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `member_key` | TEXT |  |
| `person` | TEXT |  |
| `said_on` | TEXT |  |
| `speaker` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |

### `township_roster`

The Township's list of commissioners and mayors since 1912. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `list` | TEXT, key | 'commissioners' (1912 to present) or 'mayors' (1912 to present) |
| `position` | INTEGER, key | order on the page (row by row, left to right) |
| `name` | TEXT | as printed |
| `years` | TEXT, key | as printed ('' when the page prints none) |
| `first_year` | INTEGER | the earliest year printed in `years` |
| `last_year` | INTEGER | the latest year printed, NULL when the period is open ('2000-') |
| `open_ended` | INTEGER | 1 when the printed period runs to date ('2000-', '2024 -') |
| `member_key` | TEXT | only for the Board's members since 2008, by full name |
| `source_file` | TEXT |  |

### `appointments`

Who was appointed to which post, by which vote. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `post` | TEXT |  |
| `person` | TEXT |  |
| `appointed_by` | TEXT |  |
| `start` | TEXT |  |
| `ends` | TEXT |  |
| `measure_id` | TEXT |  |
| `meeting_date` | TEXT |  |
| `ayes` | INTEGER |  |
| `nays` | INTEGER |  |
| `abstentions` | INTEGER |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `note` | TEXT |  |
| `checked` | INTEGER |  |

### `audit_officials`

Officials listed in each audit. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `audit_year` | INTEGER |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `line_no` | INTEGER, key | order on the schedule |
| `name` | TEXT | verbatim |
| `title` | TEXT | verbatim, wrapped lines joined |
| `bond` | TEXT | verbatim bond column ("(A)", "$1,000,000", ...) |
| `member_key` | TEXT | commissioner surname key when the title is a commissioner's; else NULL |

### `election_contests`

Commission elections. Provenance: outside record: Essex County Clerk election results.

| Column | Type | Note |
|---|---|---|
| `election_date` | TEXT, key | as the source gives it (ISO) |
| `election` | TEXT | the source's title |
| `contest` | TEXT, key | 'Nutley For Commissioner' |
| `reporting` | TEXT | districts or counting units reported, as printed ('20/20') |
| `under_votes` | INTEGER |  |
| `write_in` | INTEGER |  |
| `total` | INTEGER |  |
| `status` | TEXT | how final the source says the count is |
| `source_url` | TEXT |  |
| `last_updated` | TEXT | the source's own 'Last Update' stamp |
| `sha256` | TEXT |  |
| `retrieved_on` | TEXT |  |

### `election_results`

Votes for each candidate. Provenance: outside record: Essex County Clerk election results.

| Column | Type | Note |
|---|---|---|
| `election_date` | TEXT, key |  |
| `contest` | TEXT, key |  |
| `candidate` | TEXT, key | as printed |
| `member_key` | TEXT | the Board member the candidate is (member_terms), by first and last name |
| `votes` | INTEGER |  |
| `percent` | REAL |  |
| `place` | INTEGER | by votes among the named candidates (ties share a place) |
| `seated_after` | INTEGER | 1 when member_terms has the candidate on the Board 30 days after the election |
| `quote` | TEXT | the candidate's line as the source prints it |

## Money


### `bill_lists`

Each bill list and whether its lines add up to the printed total. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `meeting_date` | TEXT | meeting whose agenda posted the list |
| `list_date` | TEXT | date printed on the list |
| `line_count` | INTEGER |  |
| `parsed_total` | REAL | sum of the payment lines read |
| `stated_total` | REAL | last figure on the list's 'BILL LIST DEPARTMENT TOTALS' line |
| `status` | TEXT | reconciled \| unreconciled \| no_stated_total |
| `regular_payroll` | REAL |  |
| `overtime_payroll` | REAL |  |
| `total_payroll` | REAL |  |
| `grand_total` | REAL |  |
| `ocr` | INTEGER |  |
| `total_note` | TEXT | 'stated_total_from_departments': totals column lost in the scan |

### `payments`

Bill-list lines: payee, purpose, amount. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `line_no` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `po_number` | TEXT |  |
| `vendor` | TEXT | as printed |
| `vendor_key` | TEXT | letters and digits only, upper case: group spellings with this |
| `amount` | REAL | line total |
| `public_affairs` | REAL |  |
| `revenue_finance` | REAL |  |
| `public_safety` | REAL |  |
| `public_works` | REAL |  |
| `parks_property` | REAL |  |
| `water_sewer_utility` | REAL |  |
| `check_note` | TEXT |  |
| `raw_line` | TEXT |  |

### `vendor_totals`

The best-paid firms, with all spellings of a name together. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `vendor` | TEXT, key |  |
| `kind` | TEXT | seller \| property \| refund \| lien |
| `sells` | TEXT | what for, in plain words |
| `payments` | INTEGER | payment lines on the bill lists, all spellings of the name together |
| `paid` | REAL |  |
| `first_payment` | TEXT |  |
| `last_payment` | TEXT |  |
| `measure_id` | TEXT | one agenda line that says what the firm was hired for |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `vendor_keys` | TEXT | payments.vendor_key patterns, ';' between them |
| `set_aside` | TEXT | purchase orders left out: money that only passed through the firm |
| `note` | TEXT |  |
| `checked` | INTEGER |  |

### `budget_levy`

The tax levy by year. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `budget_year` | INTEGER |  |
| `stage` | TEXT | adopted \| introduced \| certified \| amended (from the document's title) |
| `title` | TEXT | the title on the Township's finance page |
| `amount` | REAL | amount to be raised by taxation for municipal purposes (line 07-190) |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT | verbatim (whitespace collapsed) text the amount was read from |
| `reads` | INTEGER | places in the document where the same amount was read (1 = check the page) |

### `budget_levy_cap`

How each year's levy met the State cap. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `budget_year` | INTEGER |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER | the budget's levy cap calculation sheet |
| `item` | TEXT, key | two_percent_increase, health_insurance_exclusion, ..., over_under_cap |
| `amount` | REAL | as printed; a figure in parentheses is negative |

### `tax_levy_split`

The Township's, schools' and county's shares. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `levy_year` | INTEGER |  |
| `source_file` | TEXT, key | the Annual Financial Statement |
| `page_number` | INTEGER |  |
| `item` | TEXT, key | total_levy \| school_tax \| county_tax \| municipal_and_library |
| `amount` | REAL |  |

### `audit_recommendations`

Auditors' recommendations. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `audit_year` | INTEGER | the year audited ("2025 Audit" = year ended December 31, 2025) |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `item` | TEXT, key | the auditor's number ("1", "2"); '' when the auditor recommended nothing |
| `text` | TEXT | verbatim, whitespace collapsed ("NONE" when none) |

### `audit_corrective_action`

The Township's responses. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `audit_year` | INTEGER |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `text` | TEXT | verbatim "Corrective Action Plan" paragraph on the prior year's recommendations |

## Contracts, sales and licences


### `contract_notices`

The Clerk's notices of contracts, change orders and surplus sales. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `measure_id` | TEXT, key | the resolution, 'RES 363-26' an award printed on both pages of a notice is one row |
| `printed_id` | TEXT | the number the notice prints (differs only where it misprints it) |
| `meeting_date` | TEXT |  |
| `kind` | TEXT | contract \| change order \| extension \| amendment \| agreement \| sale \| resolution |
| `process` | TEXT | 'fair and open' \| 'non-fair and open' \| 'cooperative' \| 'emergency' \| '' |
| `award_type` | TEXT | as printed |
| `awarded_to` | TEXT |  |
| `term` | TEXT |  |
| `work` | TEXT |  |
| `amount_words` | TEXT |  |
| `amount` | REAL | the one figure printed, or NULL (a rate, several figures, no cost) |
| `original_measure` | TEXT | the original contract's resolution (change orders and amendments) |
| `order_no` | INTEGER | change orders |
| `posted_in` | TEXT |  |
| `posted_on` | TEXT |  |
| `note` | TEXT | a misprint, stated: the number, the meeting day or the posting day |

### `bid_actions`

Bids received, awarded or rejected. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `measure_id` | TEXT, key |  |
| `meeting_date` | TEXT |  |
| `kind` | TEXT | 'one bidder' (the papers say only one bid or proposal came in) \| 'one bidder, rejected' \| 'rejected' \| 're-advertised' (bids came in too high; new ones sought, no words of rejection) \| 'time to award expired' |
| `what` | TEXT | 'contract' \| 'contract extended' \| 'negotiated contract' \| 'sale of surplus property' \| 'lease' |
| `subject` | TEXT | what was put out to bid |
| `firm` | TEXT | the bidder the paper names |
| `amount` | REAL | the price of the award, where one is printed |
| `reason` | TEXT | for a rejection: 'over budget' \| 'not as specified' \| 'specifications or scope changed' \| 'only one received' \| 'bidder withdrew' \| 'forms missing from the bid papers' \| 'none stated' |
| `quote` | TEXT | verbatim words, from source_file p. page_number |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `said` | TEXT | what was said about it at the meeting (verbatim), from said_file p. said_page |
| `said_file` | TEXT |  |
| `said_page` | INTEGER |  |
| `approval` | TEXT | as in change_orders |

### `change_orders`

Change orders with running totals. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `measure_id` | TEXT, key | 'RES 270-16' |
| `meeting_date` | TEXT |  |
| `contractor` | TEXT | as the agenda or the resolution names it |
| `contractor_family` | TEXT | one key per firm under its successive names ('INGLESINO') |
| `purpose` | TEXT | what the contract is for (the papers' words) |
| `professional` | INTEGER | 1: law, engineering, architecture, planning, appraisal, environmental or other consulting services; the State's 20 percent limit does not cover those (N.J.A.C. 5:30-11.6(d)) |
| `order_no` | TEXT | '1', '1-11'; NULL when none is printed |
| `change_amount` | REAL | signed: negative for a reduction |
| `amount_basis` | TEXT | 'resolution and agenda' \| 'resolution' \| 'agenda' (no resolution text online) |
| `agenda_amount` | REAL | the agenda line's figure, only when it differs from the resolution's |
| `award_measure` | TEXT | the resolution that awarded the contract |
| `award_basis` | TEXT | 'cited' \| 'matched by hand' \| 'yearly list' \| 'same firm and price' |
| `award_source` | TEXT | where the award and its price are printed (file and page) |
| `original_amount` | REAL | the contract price before any change order |
| `original_basis` | TEXT | 'award papers' \| 'resolution' \| 'new total less the change' \| 'yearly list' \| 'another change order' |
| `earlier_orders` | REAL | sum of the earlier change orders on the contract |
| `earlier_basis` | TEXT | 'resolution' \| 'earlier resolutions' \| 'yearly list' \| 'matched by hand' \| 'not found' |
| `new_total` | REAL | original + earlier + this change |
| `printed_total` | REAL | the new contract total the resolution prints |
| `percent_this_order` | REAL | this change alone, in percent of the original price |
| `percent_of_original` | REAL | the running total of changes in percent of the original price; NULL when a figure is missing |
| `list_year` | INTEGER | the yearly list that has this order (change_order_lists); NULL: on none |
| `list_original` | REAL | the original price that list prints, only when it differs |
| `after_term` | TEXT | the words saying the money pays for a period or work already past |
| `reason` | TEXT | what the resolution says the change was needed or made for (verbatim); NULL: it does not say |
| `term_ends` | TEXT | the contract's last day, as the award (or this resolution, when it was extended) prints it |
| `term_words` | TEXT | the words that say so |
| `replaced_by` | TEXT | a later resolution that rescinded or repeated this one (left out of running totals) |
| `approval` | TEXT | 'voted' \| 'resolution online, no vote read' \| 'agenda only' |
| `note` | TEXT | what a reader should know about the figures |
| `quote` | TEXT | verbatim words the amount was read from |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |

### `change_order_lists`

The yearly lists of change orders over 20 percent. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `list_year` | INTEGER | the year the list covers ("Year Ending: December 31, 2022") |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `row_no` | INTEGER, key |  |
| `read_from` | TEXT | 'text' \| 'picture' |
| `contractor` | TEXT |  |
| `project` | TEXT |  |
| `order_no` | TEXT |  |
| `measure_id` | TEXT | NULL where the list names no resolution (2007) |
| `change_amount` | REAL |  |
| `original_amount` | REAL |  |
| `earlier_orders` | REAL |  |
| `adjusted_total` | REAL |  |
| `percent_printed` | REAL | the total percentage printed on the list |
| `award_measure` | TEXT |  |

### `change_order_list_pages`

Where those lists were looked for. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `list_year` | INTEGER |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `rows_listed` | INTEGER |  |
| `state` | TEXT | 'lists change orders' \| 'blank' \| 'says: See attached File' |
| `box` | TEXT | the "no change order exceeding the 20 percent threshold" box: 'ticked' \| 'not ticked'; NULL: not read |

### `property_deals`

Property and surplus sales. Provenance: both: each row's source_kind says which.

| Column | Type | Note |
|---|---|---|
| `deal` | TEXT | the property the sales belong to, e.g. '777 Bloomfield Avenue' |
| `event_date` | TEXT | the deed's date (YYYY, YYYY-MM or YYYY-MM-DD) |
| `recorded` | TEXT | the day the County recorded it |
| `kind` | TEXT | township_buys \| township_sells \| township_releases (a street given up, no sale) \| earlier_sale \| private_sale \| lease (seller = landlord, buyer = tenant) |
| `seller` | TEXT |  |
| `seller_signed_by` | TEXT |  |
| `buyer` | TEXT |  |
| `property` | TEXT |  |
| `block_lot` | TEXT |  |
| `price` | REAL | NULL: not stated, or a token sum described in the note |
| `measures` | TEXT | the Board's ordinances and resolutions, 'ORD 3575;RES 1-25' |
| `source_kind` | TEXT |  |
| `source` | TEXT | a source_file, or 'Essex County Register, instrument 2026000770' |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `read` | TEXT | text \| eye (read from the picture of the page) \| data |
| `note` | TEXT |  |
| `checked` | INTEGER | 1: the quote is on the stored page; 0: it no longer is; NULL: not a stored page |

### `deal_quotes`

What was said about a deal. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `deal` | TEXT |  |
| `said_on` | TEXT |  |
| `speaker` | TEXT |  |
| `about` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `checked` | INTEGER |  |

### `licence_transfers`

Liquor licences that changed hands. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `licence_no` | TEXT |  |
| `kind` | TEXT |  |
| `seller` | TEXT |  |
| `seller_trade_name` | TEXT |  |
| `buyer` | TEXT |  |
| `buyer_trade_name` | TEXT |  |
| `premises` | TEXT |  |
| `effective` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `note` | TEXT |  |
| `checked` | INTEGER |  |

## Businesses and the people behind them


### `business_entities`

One row per business. Provenance: both: each row's source_type says which.

| Column | Type | Note |
|---|---|---|
| `entity_id` | TEXT, key |  |
| `legal_name` | TEXT |  |
| `normalized_name` | TEXT | upper case, no punctuation, no 'LLC' or 'Inc.' |
| `entity_type` | TEXT | LLC \| Corp \| Partnership \| SoleProp \| DBA \| Trust; NULL: not printed |
| `nj_dores_id` | TEXT |  |
| `status` | TEXT |  |
| `formation_date` | TEXT |  |
| `registered_agent` | TEXT |  |
| `primary_address` | TEXT |  |
| `mailing_address` | TEXT |  |
| `source_type` | TEXT | township_record \| outside_record \| both |

### `business_principals`

Owners, officers, agents, signatories and licence holders, each with file, page and words. Provenance: both: each row's document_type says which.

| Column | Type | Note |
|---|---|---|
| `entity_id` | TEXT |  |
| `person_or_parent_entity_name` | TEXT |  |
| `role` | TEXT | owner_10pct_plus \| officer \| manager \| registered_agent \| dba_filer \| liquor_licensee \| deed_signatory \| fds_business_interest; and, so that nothing is overstated: owner_under_10pct \| owner_pct_not_stated \| no_10pct_holder (the record says nobody holds 10%) \| attorney \| associated |
| `ownership_pct` | REAL |  |
| `effective_date` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `verbatim_quote` | TEXT |  |
| `document_type` | TEXT | township_record \| outside_record |
| `principal_kind` | TEXT | person \| entity \| none |
| `principal_entity_id` | TEXT | when the principal is itself a business: the next link of the chain |
| `basis` | TEXT | hand-read \| read by program \| imported |
| `url` | TEXT |  |
| `checked` | INTEGER | 1 the quote is on its stored page; 0 it is not; NULL no stored page |

### `address_clusters`

Addresses or registered agents that two or more businesses share. Provenance: both: each row's document_type says which.

| Column | Type | Note |
|---|---|---|
| `cluster_id` | TEXT |  |
| `normalized_address` | TEXT |  |
| `basis` | TEXT | same suite or box \| same street address \| same registered agent |
| `member_name` | TEXT |  |
| `member_kind` | TEXT | business \| licensee \| property owner \| donor |
| `entity_id` | TEXT |  |
| `address_as_printed` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `verbatim_quote` | TEXT |  |
| `document_type` | TEXT |  |
| `members` | INTEGER |  |

### `ownership_filings`

Ownership forms filed with the Township, and resolutions that mention a firm's certification. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `entity_id` | TEXT |  |
| `kind` | TEXT | land_use_form \| land_use_form_blank \| land_use_applicant \| disclosure_certification |
| `filing_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `verbatim_quote` | TEXT |  |

### `ownership_imports`

Rows of the exports described in `data/outside/README.md`. Provenance: outside record: business-ownership exports, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `row_number` | INTEGER, key |  |
| `kind` | TEXT |  |
| `data` | TEXT |  |

### `people_names`

Everyone the records name in a stated role, one row per person and role. Provenance: both: each row's document_type says which.

| Column | Type | Note |
|---|---|---|
| `name` | TEXT |  |
| `last_name` | TEXT |  |
| `person_key` | TEXT | first and last name, lower case |
| `capacity` | TEXT | commissioner \| official \| official's spouse \| appointee \| business principal \| campaign donor \| land-use lawyer or witness \| party to a sale \| property owner |
| `detail` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `document_type` | TEXT |  |
| `variant_of` | TEXT |  |

### `business_owners`

Hand-read source rows for owners and officers; `business_principals` includes them. Provenance: both: each row's source_kind says which.

| Column | Type | Note |
|---|---|---|
| `business` | TEXT |  |
| `deal` | TEXT | the property_deals.deal it took part in; '' for other businesses |
| `name` | TEXT | '' where the record names no owner (the note says so) |
| `role` | TEXT |  |
| `percent` | REAL |  |
| `as_of` | TEXT |  |
| `source_kind` | TEXT |  |
| `source` | TEXT |  |
| `url` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `read` | TEXT |  |
| `note` | TEXT |  |
| `checked` | INTEGER |  |

### `recurring_names`

Firms that recur, with payments, votes and gifts side by side. Provenance: both: Township payments and votes beside ELEC gifts.

| Column | Type | Note |
|---|---|---|
| `name` | TEXT, key |  |
| `kind` | TEXT |  |
| `does` | TEXT |  |
| `owners` | TEXT |  |
| `payments` | INTEGER |  |
| `paid` | REAL |  |
| `measures` | INTEGER |  |
| `ayes` | INTEGER |  |
| `nays` | INTEGER |  |
| `abstentions` | INTEGER |  |
| `abstained` | TEXT |  |
| `gifts` | INTEGER |  |
| `given` | REAL |  |
| `given_to` | TEXT |  |
| `gift_rows` | TEXT |  |

## Campaign money and disclosures


### `campaign_contributions`

ELEC's itemized contributions. Provenance: outside record: ELEC campaign finance, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `row_number` | INTEGER, key | the spreadsheet row (row 1 is the header) |
| `member_key` | TEXT | recipient as a Board member key (KELLY, EVANS, ...) |
| `recipient` | TEXT | ELEC's candidate name: 'TUCCI, MAURO G' |
| `elec_eid` | TEXT |  |
| `election_year` | INTEGER |  |
| `location` | TEXT | 'NUTLEY TOWN', 'ESSEX COUNTY' |
| `is_individual` | INTEGER |  |
| `contributor` | TEXT | a person 'FIRST MI LAST SUFFIX' or an organisation's name |
| `contributor_key` | TEXT | payee_family() of the contributor |
| `employer` | TEXT |  |
| `employer_key` | TEXT |  |
| `occupation` | TEXT |  |
| `contributor_type` | TEXT | INDIVIDUAL, BUSINESS/CORP, UNION PAC, MISC/ OTHER (unitemized) ... |
| `contribution_type` | TEXT | MONETARY, IN-KIND ... |
| `contribution_date` | TEXT | ISO date |
| `amount` | REAL |  |

### `campaign_finance`

ELEC's totals for each campaign. Provenance: outside record: ELEC campaign finance, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `member_key` | TEXT, key | KELLY, EVANS, ... (same keys as member_terms) |
| `person` | TEXT |  |
| `elec_name` | TEXT | the name ELEC files under: 'TUCCI, MAURO G' |
| `election_year` | INTEGER |  |
| `election` | TEXT, key | '2024 Municipal - May', '2014 General' |
| `jurisdiction` | TEXT | 'Nutley Town', 'Essex County' |
| `office` | TEXT |  |
| `party` | TEXT |  |
| `elec_eid` | TEXT | ELEC's id for the candidate's filings for that election |
| `total_contributions` | REAL | as ELEC's online summary shows them |
| `total_expenses` | REAL |  |
| `filings` | INTEGER | reports logged for that election |
| `first_filing` | TEXT | ISO date of the earliest / latest report received |
| `last_filing` | TEXT |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER | the document's section |
| `quote` | TEXT | the summary line, verbatim |

### `campaign_filings`

ELEC's list of reports filed. Provenance: outside record: ELEC campaign finance, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `member_key` | TEXT, key |  |
| `election` | TEXT, key |  |
| `elec_eid` | TEXT |  |
| `row_no` | INTEGER, key |  |
| `date_received` | TEXT | ISO date |
| `report_type` | TEXT | D-1, R-1, C-1, RQ, R1-Q, 72/24 HR ... |
| `period` | TEXT |  |
| `amendment` | TEXT |  |
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |

### `campaign_vendor_matches`

Givers whose name matches a payee. Provenance: both: ELEC contributors matched to Township bill lists.

| Column | Type | Note |
|---|---|---|
| `match_basis` | TEXT, key | 'contributor' (the giver is the payee) or 'employer' (giver's employer) |
| `name_key` | TEXT, key | the shared payee_family() key |
| `contributor_names` | TEXT | as ELEC lists them (contributor or employer) |
| `member_key` | TEXT, key |  |
| `contributions` | INTEGER |  |
| `contributed` | REAL |  |
| `first_contribution` | TEXT |  |
| `last_contribution` | TEXT |  |
| `contribution_rows` | TEXT | spreadsheet rows, for citation |
| `individual` | INTEGER | 1 when the givers are people (a shared name is weak evidence) |
| `payee_names` | TEXT | as the bill lists print them |
| `payments` | INTEGER |  |
| `paid` | REAL |  |
| `first_payment` | TEXT |  |
| `last_payment` | TEXT |  |
| `resolutions` | TEXT | agenda resolutions whose description names the payee: 'RES 284-26 (2026-10-20)' |
| `source_file` | TEXT, key | the contributions spreadsheet |

### `named_person_gifts`

Givers whose name matches an official or a business owner. Provenance: both: ELEC givers matched by name to officials and business owners.

| Column | Type | Note |
|---|---|---|
| `person` | TEXT, key |  |
| `basis` | TEXT, key |  |
| `post` | TEXT |  |
| `member_key` | TEXT |  |
| `gift_date` | TEXT |  |
| `amount` | REAL |  |
| `elec_employer` | TEXT |  |
| `elec_town` | TEXT |  |
| `sheet_row` | INTEGER, key |  |

### `disclosure_files`

The disclosure PDFs imported. Provenance: outside record: DCA financial disclosure statements, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `sha256` | TEXT, key |  |
| `file_name` | TEXT | the name the user gave the file |
| `statements` | INTEGER | statements in the file |
| `kept` | INTEGER | statements with a Nutley position (stored once each) |
| `imported_at` | TEXT |  |

### `disclosure_statements`

One row per Financial Disclosure Statement. Provenance: outside record: DCA financial disclosure statements, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `fds_id` | TEXT, key | the number DCA prints at the top right of the statement |
| `year_of_service` | INTEGER |  |
| `filed_on` | TEXT | the date printed under the number (ISO) |
| `certified_on` | TEXT | Section III date (ISO) |
| `filer` | TEXT | first, middle and last name as printed |
| `member_key` | TEXT | commissioner key ('KELLY') when the filer is that commissioner |
| `file_name` | TEXT | the user's file the statement was read from |
| `sha256` | TEXT |  |
| `page_start` | INTEGER |  |
| `page_end` | INTEGER |  |
| `spouse_name` | TEXT |  |

### `disclosure_positions`

Posts listed on each statement. Provenance: outside record: DCA financial disclosure statements, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `fds_id` | TEXT, key |  |
| `line_no` | INTEGER, key |  |
| `entity` | TEXT | 'Nutley Township - County of Essex' |
| `agency` | TEXT | 'Township Of Nutley', 'Planning Board', ... |
| `position` | TEXT | 'Commissioner', 'Public Works Director', ... |
| `term_expires` | TEXT |  |
| `page_number` | INTEGER |  |

### `disclosure_items`

Income, gifts, business interests and property listed on each statement. Provenance: outside record: DCA financial disclosure statements, supplied by the user.

| Column | Type | Note |
|---|---|---|
| `fds_id` | TEXT, key |  |
| `section` | TEXT, key | A income over $2,000 \| B fees and honoraria \| C gifts \| D business interests \| E real property in New Jersey |
| `line_no` | INTEGER, key |  |
| `name` | TEXT | as printed, or a mask (see the module docstring); E: municipality (county) |
| `whose` | TEXT | Self \| Spouse \| Dependent \| '' (not marked) |
| `pct_own` | TEXT | E only, as printed |
| `none_reported` | INTEGER | 1 when the line reports NONE |
| `page_number` | INTEGER |  |
| `public_name` | TEXT |  |

## Land-use boards


### `pb_meetings`

Planning Board meetings. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `meeting_key` | TEXT, key | 'pb:<portal id>' |
| `meeting_date` | TEXT |  |
| `title` | TEXT |  |
| `cancelled` | INTEGER |  |
| `doc_count` | INTEGER |  |
| `audio_count` | INTEGER |  |

### `pb_member_records`

Attendance and votes there of the Mayor and the commissioner member. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key | the Planning Board minutes file |
| `page_number` | INTEGER | the page of the member's line |
| `meeting_date` | TEXT | the Planning Board meeting's date (its calendar) |
| `block_seq` | INTEGER, key | the roll call's order in the file |
| `kind` | TEXT | 'attendance' (the meeting's roll call) or 'vote' |
| `member_key` | TEXT, key | EVANS, SCARPELLI, TUCCI, KELLY, ... |
| `seat` | TEXT | 'Mayor' or 'Commissioner', as the minutes print it |
| `answer` | TEXT | PRESENT, EXCUSED, ABSENT; YES, NO, ABSTAIN, RECUSED |
| `note` | TEXT | words after the answer: 'via Zoom', 'left before hearing started', 'as to Form' |
| `raw_line` | TEXT | the line as printed |
| `subject` | TEXT | for a vote: the nearest heading above it ('293 Prospect Street Subdivision') |
| `motion` | TEXT | for a vote: the minutes' words just before the roll call |
| `motion_page` | INTEGER |  |
| `block_size` | INTEGER | how many members the roll call lists |
| `block_tally` | TEXT | every member's answers counted: 'YES 7, NO 2' |
| `designee_also_voted` | INTEGER | on a Mayor's vote: the member the meeting's roll call names as the Mayor's designee also cast a vote on the same motion (N.J.S.A. 40:55D-23: Class I is 'the mayor or the mayor's designee in the absence of the mayor'); the designee is shown by position only |

### `land_use_items`

Planning Board and Zoning Board matters and outcomes. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `vote_no` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `matter_id` | TEXT |  |
| `matter` | TEXT |  |
| `kind` | TEXT |  |
| `decision` | TEXT |  |
| `tally` | TEXT |  |
| `note` | TEXT |  |

### `land_use_votes`

Each board member's vote. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `vote_no` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `member` | TEXT, key |  |
| `answer` | TEXT |  |

### `land_use_appearances`

Applicants, lawyers and experts who appeared. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `matter_id` | TEXT |  |
| `role` | TEXT |  |
| `person` | TEXT |  |
| `firm` | TEXT |  |
| `source_file` | TEXT |  |
| `page_number` | INTEGER |  |
| `quote` | TEXT |  |
| `checked` | INTEGER |  |

### `zoning_entries`

Zoning Board decisions. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER |  |
| `entry_no` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `outcome` | TEXT |  |
| `yes` | INTEGER |  |
| `no` | INTEGER |  |
| `mover` | TEXT |  |
| `seconder` | TEXT |  |
| `recused` | TEXT |  |
| `names` | TEXT |  |

### `board_mentions`

Where other boards' records mention the commissioners. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `board` | TEXT |  |
| `kind` | TEXT, key | 'member' (a commissioner or the Mayor by title) or 'board' |
| `member_key` | TEXT, key | EVANS, TUCCI, ...; '' for kind 'board' |
| `title_used` | TEXT | 'Commissioner', 'Mayor' or the Board's name as printed |
| `quote` | TEXT, key |  |

## Law


### `law_sources`

Where the law text came from. Provenance: outside record: State law.

| Column | Type | Note |
|---|---|---|
| `bundle` | TEXT, key | STATUTES \| NJCONST \| LCTOC |
| `url` | TEXT |  |
| `sha256` | TEXT | of the downloaded zip |
| `version` | TEXT | e.g. 'UPDATED THROUGH P.L.2026, c.90, and J.R.2' |
| `units` | INTEGER | sections / paragraphs / history entries parsed |
| `fetched_at` | TEXT |  |

### `law_sections`

New Jersey statutes and rules. Provenance: outside record: State law.

| Column | Type | Note |
|---|---|---|
| `citation` | TEXT, key | 'N.J.S.A. 10:4-12' \| 'N.J. Const. art. VIII, sec. I, para. 3' |
| `corpus` | TEXT | NJSA \| NJCONST |
| `title_no` | TEXT | '10' (statutes) or 'VIII' (constitution article) |
| `title_name` | TEXT |  |
| `chapter` | TEXT | '10:4' (statutes) or 'VIII.I' (article.section) |
| `section` | TEXT | '10:4-12' or paragraph number |
| `heading` | TEXT |  |
| `text` | TEXT | the official text of the unit, verbatim |
| `history_note` | TEXT | trailing 'L.1975, c.231, s.7; amended ...' line |
| `text_sha256` | TEXT |  |
| `relevance` | TEXT |  |
| `version` | TEXT |  |
| `updated_at` | TEXT |  |

### `law_history`

When each was enacted or amended. Provenance: outside record: State law.

| Column | Type | Note |
|---|---|---|
| `entry_id` | INTEGER, key |  |
| `title_no` | TEXT |  |
| `first_section` | TEXT | '1:1-3.1' |
| `last_section` | TEXT | '1:1-3.3' (same as first for a single section) |
| `origin` | TEXT | 'R.S.' (Revised Statutes of 1937) or 'C.' (compiled) |
| `text` | TEXT | verbatim entry, e.g. 'R.S. 40:70-2 amended 1948, c.21, s.1; ...' |

### `law_changes`

Changes since the last import. Provenance: outside record: State law.

| Column | Type | Note |
|---|---|---|
| `id` | INTEGER, key |  |
| `citation` | TEXT |  |
| `change` | TEXT | added \| amended \| removed |
| `old_text` | TEXT |  |
| `new_text` | TEXT |  |
| `old_version` | TEXT |  |
| `new_version` | TEXT |  |
| `detected_at` | TEXT |  |

### `law_citations`

Laws cited in Township pages. Provenance: official Township record.

| Column | Type | Note |
|---|---|---|
| `source_file` | TEXT, key |  |
| `page_number` | INTEGER, key |  |
| `meeting_date` | TEXT |  |
| `measure_id` | TEXT |  |
| `citation` | TEXT | as written |
| `normalized` | TEXT, key | e.g. 'N.J.S.A. 40A:11-5' |
| `title_key` | TEXT | e.g. 'N.J.S.A. 40A:11' (statute chapter) |
| `quote` | TEXT, key |  |
