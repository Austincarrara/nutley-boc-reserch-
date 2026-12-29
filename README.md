# Nutley Board of Commissioners research agent

A knowledge base and question-answering agent for the **Township of Nutley, NJ Board of
Commissioners** (BoC): agendas, ordinances, resolutions, minutes, meeting videos, every roll-call
vote, who held which office, and the New Jersey law the Board works under.

Every answer is grounded: each claim carries a `source_file`, `page_number` and a verbatim quote
that is checked against the stored page text, or the read-only SQL query that produced it. A quote
from a meeting recording carries the recording URL and the timestamp instead of a PDF page, and the
quote is checked against that transcript segment. When the records do not answer a question, the
agent says so.

## What is in it

| Data | Source | Where |
|---|---|---|
| Agendas, minutes, resolutions, ordinances, proclamations (2008 - today) | [nutleynj.org meetings portal](https://www.nutleynj.org/meetings/691/) and the [archive page](https://www.nutleynj.org/meeting-agendas-and-minutes) | `pages` (text of every page), `processed_files` |
| Every roll-call vote, normalized to `AYE` / `NAY` / `ABSTAIN` / `ABSENT` | certified Record-of-Vote grids (OCR), court-reporter transcripts, typed minutes (2008-2012) | `votes` |
| Votes that could not be read with certainty, and disagreements between sources | same | `vote_exceptions` (never guessed into `votes`) |
| Agenda items (what was scheduled) | agendas | `agenda_items` |
| Ordinance histories: introduced by/on, publication, hearing, adoption | each ordinance PDF's header (2016+) | `ordinance_headers` |
| Board membership, Mayors, department Directors, with the appointing quote | the records themselves | `member_terms`, `member_offices` (from `boc_members.py`) |
| Service before 2008 as stated on the record (e.g. "40 years of service") | 2008 reorganization minutes | `member_history` |
| Files the Township posted more than once (portal + archive, "Adopt" file identical to "Intro") | text comparison | `document_copies` (counted and searched once) |
| Every bill-list payment: P.O. number, vendor, amount, department split (2016 - today) | the bill list approved at each meeting (`boc_payments.py`) | `payments`, `bill_lists` (with whether the lines add up to the printed total) |
| Township budgets, annual audits, annual financial and debt statements, Moody's rating reports, affordable-housing trust fund reports, bid tallies (2008 - today) | the Township's [Budget and Financial Documents](https://www.nutleynj.org/budget-and-financial-documents), [Affordable Housing Reports](https://www.nutleynj.org/AffordableHousingReports) and [Bid Notices](https://www.nutleynj.org/bid-notices) pages | `pages`, `chunks` with `document_type = 'financial'` (undated: not tied to a meeting; one chunk per page) |
| The auditor's recommendations, what became of the prior year's, and the "Officials in Office" schedule (Mayor, each commissioner's department, clerk, CFO, attorney, magistrate) for every audit 2009-2025 | the annual audits (`boc_finance.py`) | `audit_recommendations`, `audit_corrective_action`, `audit_officials` |
| The amount raised by taxation for municipal purposes (budget line 07-190) from every introduced, amended, certified and adopted budget, 2008-2026, with the page, the verbatim line and how many places in the budget agree | the municipal budgets (`boc_finance.py`) | `budget_levy` |
| Each budget's levy cap sheet (the 2% increase, exclusions for health insurance, pensions, debt service and capital, the cap bank used, the maximum allowed and how far under it the levy came), 2020-2026; and each Annual Financial Statement's split of the whole property tax (total levy, school district tax, county taxes, the Township's own amount) | the budgets and Annual Financial Statements (`boc_finance.py`, read from the PDFs' layout) | `budget_levy_cap`, `tax_levy_split` |
| Campaign-finance summaries per member and election (NJ ELEC totals and filing logs, 1992-2028) | **outside record**: a Word compilation the user supplied; ELEC itself refuses automated access | `campaign_finance`, `campaign_filings` (`document_type = 'outside_record'`; never mixed with Township records) |
| Itemized campaign contributions to the five current members (giver, employer, date, amount) and givers whose name matches a bill-list payee | **outside record**: ELEC's contribution search, exported to .xlsx by the user | `campaign_contributions` (one spreadsheet row = one citable page), `campaign_vendor_matches` (name matches only) |
| Appointments, recurring firms, and how the Planning and Zoning Boards decided | Township minutes, resolutions and agendas, read by hand into `reference/appointments.csv`, `reference/planning_votes.csv` and `reference/land_use_appearances.csv`; every quote is looked up on its page at each rebuild (`boc_connections.py`, `boc_landuse.py`) | `appointments`, `recurring_names`, `land_use_items`, `land_use_votes`, `land_use_appearances`, `zoning_entries`; `named_person_gifts` matches ELEC givers (**outside record**) to officials and owners by name only. Report: `reports/connections.md` |
| Financial Disclosure Statements filed under the Local Government Ethics Law by Nutley officials (2020-2026): positions held, sources of income over $2,000, fees, gifts, business interests and New Jersey real property | **outside record**: statements the user downloaded from the [DCA Financial Disclosure search](https://fds.dca.nj.gov/njdca_prod/fdssearch.aspx) (`boc_disclosures.py`; the PDFs themselves stay out of git in `data/outside/fds/`) | `disclosure_files`, `disclosure_statements`, `disclosure_positions`, `disclosure_items`. Spouses' names, spouses' employers, business interests and named income sources are stored and reported as printed; dependents' names and home street addresses are left out |
| Businesses and the people behind them: owners, officers, licensees, applicants, deed signers and registered agents, each with a page and quote | Township records on file, plus exports the user downloads into `data/outside/ownership/` (`boc_ownership.py`; steps in `data/outside/README.md`). None of those exports is loaded yet | `business_entities`, `business_principals`, `address_clusters`, `ownership_filings`, `ownership_imports`; `people_names` lists every adult the records name in a stated role, for overlap review (`boc_names.py` reads the roles from the documents' text) |
| The Township's news releases, Dec 2015 to date: Sunshine notices of Board meetings, statements by the Mayor and commissioners (litigation, redevelopment, the budget), notices to residents | [nutleynj.org News](https://www.nutleynj.org/news/category/437/) (`boc_news.py`; each post is one document of type `news`, dated by its "Published on" line; posts are the Township's statements, not Board actions) | `township_news`, plus `processed_files`/`pages`/`chunks` |
| Commissioner election results, 2008-2024: every candidate's votes, place, and whether the Board's own records have them on the Board afterwards | **outside record**: the [Essex County Clerk's results pages](https://www.essexclerk.com/Election/) (2008, 2012, 2016) and the results site the Clerk links to (2020, 2024; never marked final there) (`boc_elections.py`; the pages as read are kept in `data/outside/elections/`) | `election_contests`, `election_results` |
| The Planning Board's calendar, agendas, minutes, resolutions and hearing papers, 2016 to date (none listed for 2020), and every member's attendance and votes there, including the Mayor as its Class I member and one commissioner as its Class III member (N.J.S.A. 40:55D-23) | the Township's meetings portal, Planning Board calendar (`boc_planning.py`; documents of type `planning_board`, dated by the Planning Board meeting; plan sets and drawings fetched with the other papers) | `pb_meetings`, `pb_member_records` (never part of `votes`) |
| The Township website's own pages about the Board: its roster of commissioners since 1912, its list of mayors, each commissioner's biography and the pages on the commission form of government and the Township's boards; and every file on its Public Notices pages (one per year from 2016) and its Roche redevelopment page: ordinance notices, contract-award and change-order notices, the Board's annual meeting schedules, Sunshine notices of special and continued meetings, bid notices and the other boards' notices of action | nutleynj.org (`boc_site.py`; pages are documents of type `township_page`, notices of type `public_notice`; neither carries a date of its own: a notice's date comes from its text) | `township_pages`, `township_roster` (members matched by full name only, never surname) |
| The Township's other boards: the Zoning Board of Adjustment (2016 to date), the Historic Preservation Commission, the Rent Leveling Board, the Shade Tree Commission and the Library Board of Trustees (2021 to date): their calendars, agendas, minutes, resolutions and posted attachments, and every sentence in them that names the Board or a commissioner or the Mayor by title | the Township's meetings portal, one calendar per board (`boc_boards.py`; documents of type `other_board`, the title naming the board; residents' property applications fetched with the other files) | `board_meetings`, `board_mentions` (never part of `votes`) |
| Meetings (incl. cancelled and special) and recording links | portal + archive | `meetings`, `media_links` |
| Timestamped transcripts of those recordings (audio kept only while a file is being transcribed) | `boc_media.py`: local faster-whisper, or Gemini audio when that is the chosen backend | `media_recordings`, `media_segments`, plus `pages` / `chunks` of type `transcript` |
| New Jersey statutes and constitution, with legislative history | NJ Legislature bulk files | `law_sections`, `law_history`, `law_changes` |
| Every statute a Board document cites | Board documents | `law_citations` |
| Search chunks (one per resolution / ordinance / agenda item / speaker turn) | all of the above | `chunks` + FTS5, ChromaDB vectors when a key is set |

### How each vote is read (strongest evidence first)

1. **`certified_grid`** - the X marks on the clerk-certified *Record of Vote* table printed on each
   resolution/ordinance (2010+; read with line detection + Tesseract). Columns are matched to the
   members who sat that day (`boc_members.py`), so an OCR'd header such as `HIT` (for "Kelly, III")
   is still attributed correctly; anything unresolvable goes to `vote_exceptions`. A form's own
   number is read from its "Seconded by ... No. NNN-YY" line, never from its body (a raffle licence
   number, or a resolution the form amends). A number that needed OCR repairs (`168-258`,
   `No. 145-2]`, `Now 59-19` for 259-19) is taken only when the meeting's agenda or minutes name it
   or it sits next to a confirmed number; otherwise the grid is reported (`grid_unassigned`, quoting
   the form's number line) and credited to no resolution. A form filed twice in one packet is
   stored once; copies marked differently are reported (`grid_conflict`). The reader puts back a
   table's bottom rule when the scan lost it (the "Absent/Excused" row is the last one), counts a mark
   typed off the centre of its box, and reads a member's column headed by first name or an OCR slip. A
   table left over from an older form, its member names included (RES 130-21), is not this
   resolution's vote (`grid_of_older_form`). The 28 forms no reader can take in (faint scans, votes
   typed on the State's budget sheet) were read by eye: `reference/signed_forms_read_by_eye.csv` gives
   each one's file, page and marks.
2. **`transcript`** - the member's own spoken answer to the clerk's roll call in the court-reporter
   transcript. The parser handles reporter typos (`COMMISIONER TUCCI`), spellings (`RODGERS`),
   replies with no transcribed call, remarks in the middle of a roll call ("Could you read that
   again, Mayor?" "No." is not a vote), page headers and the reporter's footer. A roll call goes on
   after members explain their votes or argue among themselves, however long, as long as only members
   and the clerk speak and no motion or second is made ("let me interrupt you one second" is neither):
   on 2012-11-20 Commissioner Evans voted no on Ordinance 3223 and argued with Mayor Petracco for
   twenty turns before the clerk called the next member; the introduction failed, "three no's, two
   yeses".
3. **`minutes_summary`** - typed minutes (2008-2012): *"All ayes on a roll call vote. Commissioner
   Evans "NAY""*, applied to the members the attendance roll call lists as present.

Each vote carries the **date it was cast**. Court-reporter files often bundle a meeting with its
continued sittings (e.g. the Dec 18, 2018 file also holds the Dec 20 continued meeting); sittings are
split by dated page headers, recording notes and the clerk's own statements. Typed minutes do the same
("A continued meeting of the Board of Commissioners was held on Friday, June 4, 2010", with the clerk
calling the roll again: that day's votes take that day's attendance, so Evans, absent on June 1 and present
on June 4, 2010, is recorded as voting on June 4). A transcript roll call
is not stored again when a certified grid exists for the same date and measure; a disagreement is
logged as `source_conflict`. The motion to go into executive session is itself a numbered resolution:
the transcript's roll call is matched to the day's certified closed-session resolution, and where the
Board closed the meeting twice, each roll call (in the order held) to the first resolution whose
recorded votes agree with it, so a closed session is not counted twice; a member the transcript missed on
that roll call is no gap when the signed form records their vote (2020-01-02, Resolutions 5-20 and 6-20).
A meeting continued to a later day is matched against the same packet, less what was voted on already:
on 2017-03-13, the March 7 meeting continued, the PBA settlement was moved as "resolution 69-17", the
packet's number for it (the agenda printed 70-17), and adopted 4-0, Commissioner Rogers abstaining ("It
would be a conflict of interest."). Signed forms of a continued meeting are dated by that day, including
a form whose header is a page before its vote grid.

**One vote is recorded once.** Beyond SHA-256 (identical bytes), `boc_dedupe.py` finds the same
document posted under different names: identical text, or the same packet scanned twice (OCR
shingle similarity, or the same set of resolution numbers). Copies keep their pages but add no votes,
agenda items or search chunks, and two readings of one certified form are reconciled into one
(a disagreement becomes a `source_conflict`). In transcripts, the motion to open or close an
ordinance's public hearing ("Anybody like to be heard on Ordinance 3519? ... Move to close.") is
recorded as `HEARING ORD 3519`, a motion to amend as `AMEND ORD 3414`, and only "Move the ordinance"
is the vote on the ordinance. A motion that rescinds a resolution without a number of its own ("rescind
Resolution No. 357-16 ... So moved.", Dec 29, 2016) is `RESCIND RES 357-16`, so its AYEs are not counted as
votes for No. 357-16. An ordinance already voted on at a sitting is not credited with a
second vote: an unnumbered motion is matched to the agenda ordinance whose title was read, or left
`UNIDENTIFIED` (its summary keeps what was read). A bare "I'll move it." right after a hearing is closed is the vote on that ordinance. When a member votes Aye on a list but abstains on one item ("Aye, with the exception of Item Number 25-00890, which I abstain on."), the AYE stays in `votes` and the member's words go to `vote_exceptions` as `partial_abstention`. A member who answers, is queried ("No?") and answers differently is recorded with the corrected answer, and both answers are kept as `vote_corrected` ("Aye. … No, no. All right. I'm mixed up guys, sorry.", Feb 19, 2019); so is one who takes back a finished answer in the same breath ("Aye. Oh, I'm sorry. I abstain.", Dec 1, 2020, an abstention as the signed form records). When the Board takes a roll call again ("Revote. … call the roll again.", June 20, 2017), the revote is the vote and the first answers are kept as `superseded_by_revote`, so nothing is counted twice. Courtesies are not votes ("No worries. Thank you." is not a NAY).

**What the clerk typed beside a mark** ("ABSTAINED DUE TO CONFLICT", "Stepped Away", "Exited at 7:50 PM", "Via Phone") is
kept as an exception with reason `clerk_note`, and decides what a mark means where the two differ: an abstention typed in
the Absent/Excused row is `ABSTAIN` (Cocchiola, RES 308-10 and 218-11), "Stepped Away" in the Not Voting row is `ABSENT`
(Tucci, RES 170-17 to 173-17). A roll call broken off by a remark and resumed is one vote; one stopped and taken again keeps
only the second, with the first answers as `superseded_by_revote`.

## Architecture

| Module | Role |
|---|---|
| `sync_boc.py` | Weekly sync: discover new documents, download (SHA-256 dedup), re-check recently replaced files, ingest, refresh NJ law, the Township news, the Planning Board's and the other boards' records, the Township website's Board pages and public notices, embed, run the eval |
| `boc_scrape.py` | Portal and archive discovery, polite downloading, `remote_documents` / `meetings` / `media_links` |
| `boc_media.py` | Download meeting recordings, transcribe with timestamps, redact private details, index the segments |
| `boc_pdf.py` | Text extraction (pdfplumber) with OCR fallback (Tesseract) for scanned pages |
| `boc_ingest.py` | Orchestrates one document: classify, extract, chunk, read votes, store; `--rederive` recomputes everything derived from stored text |
| `boc_rag.py` | Structure-aware chunking, FTS5 keyword search, ChromaDB + Gemini embeddings, hybrid (RRF) retrieval |
| `boc_votes.py` | Vote ledger: certified grids, transcript roll calls, typed minutes, sittings, measure identification |
| `boc_members.py` | Who sat on the Board, Mayors and department Directors, each period backed by a verbatim quote |
| `boc_ordinances.py` | Ordinance header parsing (introduced / hearing / adopted dates) |
| `boc_statutes.py`, `boc_law.py` | NJ statutes/constitution ingestion and citation extraction |
| `boc_db.py` | Schema, migrations, and the read-only query path (see Guardrails) |
| `boc_agent.py` | Router (`SQL_VOTES` / `RAG_DOCS` / `BOTH`), evidence gathering, answer drafting, deterministic citation verification, self-audit, `agent_lessons.json` |
| `boc_dedupe.py` | Re-posted copies of one document (by text, not bytes) and reconciliation of their certified votes |
| `boc_payments.py` | Bill lists -> `payments` (P.O., vendor, amount, department split) and `bill_lists` (does each list add up to its printed total?) |
| `boc_finance.py` | Annual audits -> the auditor's Summary of Recommendations (`audit_recommendations`), the Corrective Action Plan on the prior year's (`audit_corrective_action`) and the Officials in Office schedule (`audit_officials`), verbatim with file and page; each municipal budget's tax levy for municipal purposes (`budget_levy`), its levy cap sheet (`budget_levy_cap`) and each Annual Financial Statement's split of the property tax (`tax_levy_split`) |
| `boc_campaign.py` | Imports outside records the user supplies: a Word compilation of NJ ELEC campaign-finance summaries -> `campaign_finance`, `campaign_filings`; ELEC's itemized contributions export (.xlsx) -> `campaign_contributions`, plus giver/payee name matches -> `campaign_vendor_matches` |
| `boc_news.py` | Reads the Township's news releases: title, publication date, body and links of each post, stored once by the SHA-256 of its text (a re-posted text is a duplicate; an edited post replaces its copy); the weekly sync fetches new posts |
| `boc_elections.py` | Reads Nutley's commissioner election results from the Essex County Clerk (outside record): each candidate's line as printed, the count's status, and whether `member_terms` has the candidate on the Board afterwards |
| `boc_disclosures.py` | Imports Financial Disclosure Statements the user downloads from DCA (outside record): keeps statements with a Nutley position, stores each once by its FDS number, and leaves out dependents' names |
| `boc_ownership.py` | Builds the ownership tables and the index of names; follows an owner that is itself a company up to the people behind it (`--chain`), looks up a person or agent (`--who`), groups businesses sharing an address, and reads DORES, ELEC Form BE, trade-name, ABC and MOD-IV exports. The importers have been tested on made-up files only |
| `boc_names.py` | Reads every Township document for people named in a stated role (lawyer, employee, board member, applicant, speaker, payee, candidate) and adds them to `people_names`. Children, and people named only for an illness or disability, are skipped; misspellings are marked with the name they probably stand for |
| `report_ownership.py` | Writes `reports/names_newly_found.md` (people the index had missed, and donors who also held a role or were paid), `reports/ownership_gaps.md` (businesses whose owners are unknown, by money paid), `opra_requests.md` (a records request for each), `ownership_links.md` (ties between owners, donors, officials and votes) and the matching CSVs |
| `boc_schema_doc.py` | Writes `docs/schema.md` from the live database |
| `boc_planning.py` | Reads the Planning Board's calendar (2016 to date) into `pb_meetings` and its files into the document store (SHA-256, OCR); reads every member's lines from its minutes' roll calls and votes into `pb_member_records`, with the heading and motion above each vote and every member's answers counted; flags a vote on which the member the roll call names as the Mayor's designee voted with the Mayor; the weekly sync refreshes every year from 2016 |
| `boc_site.py` | Reads the Township website's pages about the Board (the roster since 1912, the list of mayors, the biographies, the boards' pages) into `township_pages`, keeping a page found at two addresses once (SHA-256 of its text); reads the roster and the mayors list row by row into `township_roster`; registers every file on the Public Notices and Roche pages (blank forms and outside links left out) and downloads and reads them like any other document |
| `boc_boards.py` | Reads the other boards' calendars (zoning, historic preservation, rent leveling, shade tree, library) into `board_meetings` and their agendas, minutes, resolutions and attachments into the document store (SHA-256, OCR); keeps each sentence naming the Board, or a commissioner or the Mayor by title, in `board_mentions`; the weekly sync refreshes every listed year |
| `boc_contracts.py` | Change orders since 2008 (contractor, amount, original price, running percentage, the reason the resolution gives), the yearly lists of change orders over 20 percent bound into the budgets, and what became of each bid opening (rejected, one bidder) -> `change_orders`, `change_order_lists`, `change_order_list_pages`, `bid_actions`. Hand-read rows are in `reference/`, each with its file, page and quote |
| `boc_rules.py` | The State's rules for municipalities (N.J.A.C. Title 5, as posted by the Division of Local Government Services) and the Local Finance Board's ethics opinions -> `law_sections` (corpus `NJAC`, `LFB`). The opinions concern other towns' officials, names removed: they show how the law has been read, never a finding about a Nutley commissioner |
| `reference/roll_call_labels.csv` | Votes whose words do not say what was voted on, tied to their measure by reading the page; each row says why. A row that no longer fits exactly one roll call is skipped with a warning |
| `boc_notices.py`, `report_contracts.py` | **Not finished.** `boc_notices.py` is used only for the ordinance statuses in the report; `report_contracts.py` is not used yet: the Clerk's legal notices (ordinance votes, contract awards) and the report's sections on change orders and bidding |
| `report_boc.py` | Writes `reports/boc_knowledge_report.md` and CSVs (meetings, ordinances, split votes, non-fair-and-open contracts, closed sessions, `member_payments.csv` for bill-list lines made out to Board members by name, `commissioner_disclosures.csv` and `disclosure_matches.csv` for the disclosure statements) from the read-only database |
| `overview_boc.py` | One-page HTML overview (`reports/overview.html`): coverage, findings, members, the eval questions and the modules, all read from the database and the report |
| `eval_boc.py` | Thirty-six ground-truth questions (the spec's ten plus payments, abstentions, campaign finance, contributions, the annual audits, a redevelopment plan, a settlement, the tax levy, a member marked yes on votes they missed, two votes on which the transcript and the signed form disagree (one the 2022 Mayor's own appointment), an ordinance whose introduction was voted down, an election result, a budget workshop known only from a notice and an agenda, a Planning Board vote, a Historic Preservation Commission record, the Township website's roster, and a public notice continuing a meeting); exits non-zero unless all pass |

All models are Pydantic v2 (`boc_models.py`); settings come from `boc_config.py` (env prefix `BOC_`).

## Setup

```bash
python3.13 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
sudo apt-get install -y tesseract-ocr poppler-utils      # OCR + PDF rendering
export GOOGLE_API_KEY=...                                   # optional, see below
```

**The knowledge base.** A fresh clone has no database: the 3 GB of meeting PDFs and the statute files
are not in git (they are public, and `python sync_boc.py --full` downloads and reads them again). The
database built from them ships compressed in `seed/` (four parts; see `seed/SHA256SUMS`). Restore it with

```bash
mkdir -p data && cat seed/boc.sqlite3.xz.part-* | xz -d > data/boc.sqlite3
(cd seed && sha256sum -c --ignore-missing SHA256SUMS) && sha256sum data/boc.sqlite3   # compare with the last line of SHA256SUMS
```

The ELEC files the user supplied are kept in `data/outside/` so the campaign tables can be rebuilt.

**Gemini key.** Get a free key at <https://aistudio.google.com/apikey>. The code reads it only from
the `GOOGLE_API_KEY` environment variable and never writes it anywhere. Models are configurable:
`BOC_CHAT_MODEL` (default `gemini-3.5-flash-lite`; Google retired `gemini-2.5-flash` and routes it
there) and `BOC_EMBEDDING_MODEL` (default `gemini-embedding-2`). Calls are throttled to the free
tier (`BOC_GEMINI_RPM`, default 10/min). Retrieval defaults are generous (`BOC_RAG_TOP_K` 80,
`BOC_MAX_SQL_ROWS` 0 = no cap, `BOC_MAX_RETRIES` 4); embedding runs to completion unless
`BOC_EMBED_MAX_PER_RUN` or `BOC_EMBED_MINUTES` is set above 0.

**Meeting recordings.** `pip install -r requirements-media.txt` and have `ffmpeg` on the path.
The default backend is local faster-whisper (`BOC_WHISPER_MODEL`, default `base`, CPU). Set
`BOC_TRANSCRIBE_BACKEND=gemini` to use `GOOGLE_API_KEY` instead; those calls share
`BOC_GEMINI_RPM`. When `GOOGLE_API_KEY` is set, a YouTube meeting with no audio file is
transcribed from the public URL, with no download. Google's free tier allows about 8 hours of
YouTube video per day. `BOC_TRANSCRIBE_MAX_PER_RUN` and `BOC_TRANSCRIBE_MINUTES` of 0 mean no cap.
The weekly workflow sets both so one run finishes; `python boc_media.py --all` backfills the rest.
Recordings are written under `data/media/` and deleted after transcription. A speaker name is
marked automatic or uncertain unless the speaker named themselves or the minutes confirm it.

**Without a key** everything except embeddings and LLM drafting works: search uses FTS5, and the
agent runs in *evidence mode*, returning the verbatim records and SQL rows that answer the question
instead of a written summary. Citations are verified the same way.

## Usage

```bash
python sync_boc.py                 # weekly sync (every portal year and the archive; BOC_SYNC_ALL_YEARS=false for current + previous year)
python boc_ingest.py --all         # ingest every downloaded PDF not yet processed
python boc_ingest.py --rederive    # recompute votes, agenda items, citations, ordinance headers, offices
python boc_ingest.py --rederive --chunks   # ... and rebuild the search chunks
python boc_ingest.py --minutes-grids       # read the certified vote forms filed inside minutes packets
python boc_agent.py "How did Commissioner Evans vote on Resolution 302-09?"
python boc_payments.py --rebuild   # re-read every bill list after a parser change
python boc_finance.py              # re-read the audits' recommendations, officials schedules and budget tax levies (--show 2012)
python boc_campaign.py --import "ELEC summary.docx"   # add a campaign-finance compilation (stored once, by SHA-256)
python boc_campaign.py --contributions "contributions.xlsx"   # add ELEC's itemized contributions export (once, by SHA-256)
python boc_campaign.py --rematch   # recompute giver/payee name matches after new bill lists
python boc_elections.py            # commissioner election results from the Essex County Clerk (saved pages are reused)
python boc_news.py                 # the Township's news releases (first run: every listing page; --show lists Board-related posts)
python boc_disclosures.py data/outside/fds/*.pdf   # add downloaded disclosure statements (each file once, by SHA-256; --dry to preview)
python boc_planning.py              # the Planning Board's records (first run: every year since 2016; --members-only re-reads the roll calls)
python boc_boards.py                # the other boards' records (first run: every year listed; --mentions-only re-reads the mentions)
python boc_site.py                  # the Township website's Board pages and public notices (--pages-only, --discover-only)
python boc_media.py                 # transcribe recordings not yet done (--all ignores the per-run budget; --status)
python eval_boc.py                 # 31 ground-truth questions; --json for a machine-readable report
python report_boc.py               # knowledge report + CSVs in reports/ (--after 2026-11-05 for "what changed since")
python overview_boc.py             # reports/overview.html, a one-page summary of the above
python boc_dedupe.py               # mark re-posted copies and reconcile their votes (also run by --rederive)
pytest -q                          # unit and integration tests
```

Example questions: *Who was mayor in 2014? · When was Ordinance 3407 adopted? · How many NAY votes
were cast on Resolution 302-09? · Which company did Resolution 284-26 award a contract to? · Tell
me the history of Commissioner Kelly · What does N.J.S.A. 40A:2-17 require for a bond ordinance? ·
How much did the Township pay 777 Nutley, LLC in 2025? · Which bill items did Commissioner Tucci
abstain on? · What campaign contributions did Commissioner Petracco report for 2024? · Did Thomas
Greco Publishing contribute to any commissioner's campaign? · Which campaign contributors are also
Township vendors? · What business interests did Commissioner Tucci list on his financial disclosure
statement? · How many votes did Carmen Orechio get in the 2008 commissioner election?*

## Schedule

`.github/workflows/sync_boc.yml` runs `sync_boc.py` **every Wednesday at 11:17 UTC** (6:17 a.m.
EST / 7:17 a.m. EDT), the morning after the Board's Tuesday meetings, again **on Saturdays at 15:41
UTC** (for minutes and vote forms posted later in the week), and on demand. The knowledge base
persists in the Actions cache. A run unpacks `seed/` when there is no cache yet or when the committed
snapshot is newer than the one the cached database started from (its checksum is kept in
`data/seed_sha256`): the sync then fetches anything posted since, and the vectors already embedded are
kept (`python sync_boc.py --adopt-snapshot`). The Saturday run also keeps that cache from expiring,
since GitHub deletes a cache unused for 7 days.
When the parsing code has changed since the stored rows were derived, the sync derives them again
from the stored page text (a fingerprint of the code is kept in `kb_meta`), so a parser fix applies to
every meeting, not only new ones. The sync report is uploaded as an artifact. Store the key as the
repository secret `GOOGLE_API_KEY` (optional). The run **fails** if any eval case fails, so a
regression is visible and is fixed in code, not silently by CI.

Without GitHub, the equivalent cron line:

```cron
17 6 * * 3,6  cd /path/to/nutley-boc && . .venv/bin/activate && python sync_boc.py >> data/sync.log 2>&1
```

## Guardrails

* **Read-only SQL, three layers**: `validate_select` accepts one `SELECT`/`WITH` statement only; the
  connection is opened `mode=ro` with `PRAGMA query_only`; an SQLite authorizer denies every action
  except reads. LLM-written SQL that fails any layer is reported, never executed.
* **Zero-hallucination grounding**: every claim needs a verified quote (whitespace-normalised, exact
  otherwise; a quote found on a neighbouring page is re-cited to that page, and one that differs from
  the page only in letter case, or only by restoring a letter the scan dropped ("Record of Vote" where
  the scan prints "Record f Vote"; digits must match exactly), is replaced by the page's own text) or
  the SQL that produced it. A signed vote form's grid cannot be read member by member from its text, so
  how a member voted on a form is cited from the ledger query, not quoted from the grid.
  Unverified claims are removed and the failure is logged. The model is shown the pages its SQL rows
  cite (a roll call, a budget line) so it can quote them, and may quote nothing else; when a roll call's
  measure was moved on the page before it ("this is Resolution 167-25 ... I move the resolution"), that
  page is shown too.
* **Routing**: the model chooses the tools, but a question the deterministic router sends to `BOTH`
  (it names a member, a measure number, money, an audit, a budget figure or a campaign) keeps both.
  An answer that uses the outside campaign record always says so.
* **Self-audit**: after drafting, the answer is graded against the evidence. A failure writes one
  concise, reusable rule to `agent_lessons.json` (near-duplicates only bump a counter) and the
  question is retried with `BOTH` tools. Lessons are fed into later prompts. Part of the audit is
  deterministic: where a query is written to return exactly the items an answer must name (the
  measures a member asked to be marked yes on), a draft that leaves one out fails, and the retry is
  told which ones. The model's own audit had passed such a draft twice.
* **Direct answers from evidence**: questions about incentives, connections, who benefitted and what the law requires are
  answered directly from votes, contracts, amounts, gifts, disclosures and statements on the record, each cited.
* **Provenance always shown**: queries may join Township and outside-record tables; `sql_provenance` asks SQLite which
  tables a query read and labels every result and claim, whatever the model wrote.
* **No secrets in code**: the key is read from the environment at call time only.

### Which measure a transcript roll call is on

The clerk rarely says the number before calling the roll, so each roll call is tied to its measure
by the strongest of: the number spoken in the motion; an ordinance just read or whose hearing was
just closed ("I'll move it."); the agenda item the motion's words match; or the resolution's own
filed text read aloud (`text_match`). For the last, each resolution is cut out of its packet at its
own form lines, wording that three or more resolutions of the same year share (contract
boilerplate) is ignored, and the match must be at least three times stronger than any other
resolution of that meeting and not one whose number is spoken at another roll call. Anything less
certain stays `UNIDENTIFIED`. Further rules, each from a case found in the transcripts:

* **A resolution's own text outranks its agenda line's words.** Where one roll call's reading carries
  a resolution's particular wording, another roll call does not take that resolution because the words
  of its agenda description occur in its talk: on 2017-01-17 the motion to close the Green Acres
  hearing (p.11) had been filed as Resolution 23-17, which was read and moved at p.22. Two safeguards:
  an amount from the description read at the vote keeps the agenda match ("$80,750 dollars", Resolution
  54-11 on 2011-03-01), and a reading the agenda ties to a resolution whose text the packet lacks claims
  nothing, because its text match cannot tell the two apart (2012-09-18: the packet runs Resolution
  236-12 into the Verizon tax-appeal resolution). Across all transcripts this re-filed 31 roll calls:
  14 previously unidentified votes now have their resolution, 12 votes moved to the right resolution or
  to the procedural motion actually made (closing a hearing, the bills, executive session), and 5 votes
  that had been given a resolution only by its agenda wording are now `UNIDENTIFIED`.
* **Signed forms bound into the minutes (2010-2015).** Before 2016 the Township posted no resolution
  packets: each meeting's signed forms are bound into its minutes after the transcript. Each form is
  read from its heading to its vote grid (skipping transcript pages, and a number whose labels the scan
  scrambled, "No. Seconded by: 56-13", is read from the header), and wording common to three or more
  forms of that year is ignored. A form whose number cannot be read still takes part as an unnamed
  candidate, so a reading that matches it best stays `UNIDENTIFIED` instead of taking a neighbour's
  number. This tied 218 roll calls to their resolutions; each was previously counted twice, once on
  the signed form and once as an unidentified transcript vote.

* **Numbers said aloud.** "Ordinance Number 34-65", "the ordinance is 3229", "This is 3591, an
  ordinance" and "heard on 3339" are read as ordinance numbers. A number is kept only if that
  ordinance is current at the meeting: its first recorded date (agenda, header, signed form) is no
  more than 120 days after the meeting and its last no more than 180 days before it; an unknown
  number is judged by its three nearest known neighbours on each side. So "34-43" read on
  2021-04-06 is not taken for Ordinance 3443, adopted June 4, 2020.
* **Hearings.** A hearing opened or closed without its number is credited to the agenda's one
  ordinance up for adoption whose distinctive title words were heard (`HEARING ORD 3501`, 2022-11-01),
  else to the ordinance up for adoption (agenda or file) most of whose title was read, clear of the
  others (the cannabis ordinance, 3473, on 2021-06-01); a stray word is not enough (the 2017-04-18
  budget hearing mentioned "water", the subject of Ordinance 3352). Otherwise it is `PUBLIC HEARING`,
  kept apart from `PUBLIC COMMENT` (the residents' comment period). The motion right after an
  ordinance's hearing is closed is its adoption, even when nothing in the motion's words says so.
* **Ordinances the agenda misses.** The agendas parsed from the packets miss ordinances (the
  2016-04-19 agenda lists none; on 2018-12-04 it has 3401-3403 but not 3407-3412, introduced that
  night). Each sitting's ordinances are therefore its agenda's plus those whose own files name that day
  for their introduction or adoption (`ordinance_headers`), and a motion that reads an ordinance's title
  without its number is matched to them the way agenda lines are, labelled `ordinance_file_match`. A
  file's date is a plan, like an agenda line, not proof of a vote; an introduction is recognised by its
  formula ("passed to a second reading"), otherwise the step the files name for the day is used. Two
  ordinances whose titles are the same (two handicapped-parking ordinances, 3563 and 3564, on
  2024-10-01) name neither. With the rules below for ordinances read together, this named 41 roll calls
  that had been unidentified, corrected or completed the measures of 21 more and set or corrected the
  step (introduction or adoption) of 80; one more, Ordinance 3381's introduction on 2018-03-06, is
  counted from its signed vote form.
* **A number corrected as it is said** counts as the corrected number: "Would anybody like to be heard
  on ordinance #3359? ... 58, I'm sorry. I read the wrong number." (2017-06-08) closes the hearing on
  Ordinance 3358, and "I move the ordinance" then adopts 3358, not 3359.
* **Procedural motions.** "Go into executive", "closed session" and "exclusion of the public" are
  `EXEC SESSION`, but not a question about it asked after the motion was seconded, and not a
  resolution that only mentions executive sessions (the 2014-12-02 meeting schedule). The clerk's
  correspondence ("We received a letter ... requesting a raffle license") is `COMMUNICATIONS`, not
  the raffle resolution read later; "Communications" in a firm's name is not. A procedural word
  followed by "I move the resolution" gives way to the resolution.
* **Several measures, one motion.** "I move all three ordinances" records a vote on each ordinance
  read by number since the last vote, and on those read by title alone when the count said is more
  (2018-12-04: 3407 and 3408 by number, the Water Utility bond ordinance, 3409, by title; then "So I
  move both of these ordinances", the Roche-site financial agreements 3411 and 3412).
* **Ordinances read or heard together.** Numbers read as a list ("Ordinance Nos. 3261, 3262, 3263,
  and 3264"; "the next two ordinances, 3594 and 3595"; or the numbers alone, "I have 3257, 3258, 3259,
  3260") or one after another, then a hearing on "these ordinances" or a motion "that these ordinances
  be passed", record a vote on each; so does "Move the ordinance." right after a hearing closed on
  several at once (the 2013 salary ordinances; 3309-3312 on 2015-07-07; 3480 and 3482 on 2021-11-04).
  A list ends at a number more than 20 from its first. A number said after a plural description is the
  one voted on ("I move these ordinances ... I move Ordinance Number 3477", 2021-09-07), and a hearing
  held together does not join adoptions voted one by one (3594 and 3595, 2025-08-05).
* **The introduction formula closed by "I move the resolution."** is still the ordinance's
  introduction (Ordinance 3352, 2017-03-13).
* **A number the agenda misprints is taken from the packet** when the meeting's own packet has a
  signed form with that number and the reading does not match another resolution's text better; it
  is not taken when a procedural motion follows it ("continue the meeting") or when the text read is
  another resolution's (on 2025-12-02 "345-25" was said for the Northwest Essex agreement, whose
  signed form is 349-25).
* **Motions to open or close a hearing are not the measure heard.** "Move to close the public
  hearing" (or a bare "Move to close." after public comment) is never matched to the budget or
  resolution whose hearing it closes, even when the talk before it has that item's words.
* **The budget's steps are told apart by what was moved.** On a budget night the introduction,
  amendment and adoption share their words; the motion's own wording ("Move to adopt the budget
  amendment.", "hereby adopted", "said budget be published") picks the one agenda item for that
  step (2020-09-15: amendment 202-20, adoption 203-20). A capital budget's amendment is not a step
  of the municipal budget.
* **The Mayor's appointment.** "… be appointed as Mayor" is the agenda's *Appointment of the Mayor*
  (2016, 2020, 2022), not *Office of the Mayor / Mayor …*, whose reading is the Walsh Act preamble.
  Members' surnames in an agenda description are not evidence (every reading that night says them),
  and a description left with one word counts at most half.
* **Agenda bullets.** Lines that start with a symbol-font bullet (U+F076 starts 1,521 lines of the
  2016-2026 agendas) are read; RES 90-20 and 116-24, the 2020 and 2024 Mayor appointments, and the
  2024-2026 budget resolutions had been hidden by them.
* **Agenda numbers already used.** When an agenda gives an item a number that a signed form records
  for a resolution adopted at an earlier meeting (RES 48-24 on the 2024-03-05 agenda), a reading
  that matches the item is left `UNIDENTIFIED`, with the conflict in its summary, rather than given
  the next-best resolution's number.

## Data coverage and known gaps

* The portal holds agendas and minutes from 2008, resolutions/ordinances/proclamations from 2016,
  reports from 2018, and meeting videos from Oct 2014. Nothing before 2008 is online.
* Some held meetings have no minutes online (the `meetings` table lists every meeting; compare with
  `processed_files`). Recent minutes are usually posted weeks after the meeting. Each agenda's MINUTES
  heading lists the earlier minutes the Board is to approve; `report_boc.py` reads those lists (2008-2026)
  and checks each against what is posted, so minutes that were written but never posted, and meetings
  missing from the Township's calendar (budget workshops, continued meetings), are listed for an OPRA
  request in report section 9 and `reports/minutes_listed.csv`. A continued sitting whose minutes are bound
  into an earlier meeting's file counts as posted. The same section lists Board meetings announced by a
  Sunshine notice on the Township's News page that are missing from the calendar, quoting each notice.
* Resolution and ordinance PDFs are often posted **before certification** (blank vote grid,
  `grid_blank`); the weekly sync re-checks recent files and re-ingests a replaced file. A form filled in for
  one member only (`grid_incomplete`: "ABSTAIN" typed ahead for the member a May 21, 2024 resolution appoints)
  shows how no one voted, so no vote is stored from it.
* A posted transcript can go on with another meeting's pages: the August 6, 2013 file is, from p.30, the
  April 25, 2013 transcript with the presiding member's name changed. `boc_dedupe.find_repeated_pages` finds
  such runs (six pages or more), the `repeated_pages` table lists them, and nothing is read from them.
* Votes are recorded only from what the documents show. `vote_exceptions` lists every response that
  was unreadable, every member present but not captured, and every source conflict.
* A transcript roll call whose measure cannot be identified is stored as `UNIDENTIFIED <date>#<n>`.
  Where a certified form also exists for that vote, the two may describe the same roll call.
* Bill lists: each list's lines are checked against its printed total. Lists that do not add up
  (mostly 2016 scans) are marked `unreconciled` and the agent says so when it uses them. Vendors are
  matched on their name as printed, so one payee printed two ways (`COUNTY OF ESSEX, NEW JERSEY`,
  `COUNTY OF ESSEX NJ`) is two rows unless the question names the common words.
* Outside records: NJ ELEC and the DCA financial-disclosure search are public but refuse automated
  access. Campaign-finance *summaries* enter only through a document the user supplies
  (`boc_campaign.py`); they are labelled as an outside record, and the agent says so when it uses them.
  Itemized contributions enter the same way (an ELEC export the user supplies). A giver is linked to
  a payee only by *name* (`campaign_vendor_matches`): the same name can be a different firm, an
  employee is not the employer, and the report names organisations only. Nothing in the data says
  whether a law was broken.
* Election results come from the Essex County Clerk, whose site lists Nutley's commissioner elections from
  2008; the 2004 and earlier results are not there. The 2020 (vote-by-mail) and 2024 counts are as last
  posted on the results site, which never marked them final, so the certified totals may differ slightly.
* Financial disclosure statements enter only as PDFs the user downloads (`boc_disclosures.py`); the
  files supplied so far hold the commissioners' statements for 2020 and 2026 (Kelly 2021-2026; Tucci
  2020 only). Report section 6.13 compares the organisations named on any Nutley statement with
  bill-list payees and campaign givers *by name only*; filers other than commissioners appear by
  position, never by name. Section 6.12 lists bill-list lines made out to Board members by name and
  quotes the Township Code provision (§ 127-32, Medicare premium reimbursement) that the record ties
  them to; the reason for each line is not printed on the bill lists.
* Finance records (budgets, audits, statements) are discovered on the Township's finance pages, not the
  meetings portal, and are stored undated. The audits' "Officials in Office" schedules sometimes list
  only one of a year's office-holders (2016, 2020, 2024) or date a change to the election rather than the
  reorganization meeting; report section 8.6 sets them against the Board's own records. Section 8.7
  lists court docket numbers whose captions name different parties in different records. Scanned audits
  keep their OCR errors verbatim ("05/08112" for 05/08/12).
* Department reports (Public Safety, Code Enforcement, Shade Tree, 2018 - today) are mostly scans; their
  cover pages OCR poorly, the figures inside read better.
* Planning Board records come from its own calendar (2016 on; the portal lists no Planning Board meetings in 2020). Only roll calls printed member by member are read; many votes are minuted only as "unanimously passed" and carry no names. Every member's lines are kept (`pb_member_records`); `reference/planning_votes.csv` describes the matters. Planning Board votes are never counted as Board of Commissioners votes. Report section 6.15 has the seats, the attendance, the votes, the Board's redevelopment referrals to the Planning Board, and the four 2025-2026 votes on which the minutes list both the Mayor and the Mayor's designee as voting.
* The Township website's pages and notices carry no dates. The roster and the list of mayors print years only, and are set beside the record in report section 3.2, which shows where they differ; the biographies give no dates for the roles they name (report section 6.17). The 2027 meeting schedule's text prints some lines over each other, so three of its dates cannot be read from it (report section 9.1).
* The other boards' records come from their own calendars (the zoning board's from 2016, the others' from 2021). Only sentences naming the Board or a commissioner or the Mayor by title are kept as mentions, because some residents and board members share the commissioners' surnames. The zoning board's attachments, including residents' and businesses' property applications, are fetched with the other posted files. The Library Board of Trustees' meetings carry no files on the portal.
* An "Adopt" ordinance file is not proof of adoption: 36 of them repeat the introduction file word
  for word. The report counts an ordinance as adopted only on a recorded adoption roll call.

Coverage on 2026-12-24: 4,504 files (4,433 documents once 71 re-posted copies are counted once, including
576 Township news releases, 435 Planning Board files from 2016-2026 with 498 lines for the Mayor and the
commissioner, 406 files of the Township's other boards from 2016-2026 with 42 sentences naming the Board or a
member by title, 407 public notices and 17 pages from the Township's website with its 77-row roster of
commissioners and mayors since 1912, and 7 outside records such as the county's election results), 56,393
document pages, 518 Board
meeting dates (501 held, 443 with minutes online), 9,559 roll calls and 46,626 member votes
(23,031 from certified forms, 17,893 from transcripts, 5,702 from typed minutes), 553 ordinance numbers,
54,742 bill-list payment lines from 258 bill lists, 124 Township finance records (7,803 pages; 17 annual
audits, 2009-2025, with 58 recommendations and 335 officials-schedule rows), 373 department reports, 1,243
itemized campaign contributions (outside record), 55,955 NJ statute sections, 388 sections of the State's rules for
municipalities and 52 ethics opinions. 585 spoken roll calls still have no identified measure (842 on 2026-12-22).
