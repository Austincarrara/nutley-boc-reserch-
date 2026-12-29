"""Writes ``docs/schema.md`` from the live database: every table, its columns, and where its rows come from.

    python boc_schema_doc.py
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from boc_db import MIXED_TABLES, OUTSIDE_TABLES, connect

GROUPS: tuple[tuple[str, dict[str, str]], ...] = (
    ("Documents and text", {
        "processed_files": "One row per ingested file, by SHA-256, so no file is read twice.",
        "pages": "The text of each page (for a spreadsheet, each row). Every citation points here.",
        "chunks": "Passages of the pages for search.", "chunks_fts": "Keyword index over `chunks`.",
        "chunk_tombstones": "Passages to delete from the vector store.", "fts_state": "State of the keyword index.",
        "remote_documents": "Files listed on the Township's website.", "document_versions": "A posted file that was later replaced.",
        "document_copies": "Files that repeat another file.", "repeated_pages": "Transcript pages that repeat another meeting's transcript.",
        "media_links": "Meeting video links.",
        "media_recordings": "Download and transcription status of each recording. The audio is not kept.",
        "media_segments": "Timestamped transcript segments. A quote is copied from text; timestamp is the offset in the recording.",
        "kb_meta": "Versions of the derived data.",
        "township_pages": "Pages of the Township's website.", "township_page_html": "Raw copies of two of those pages.",
        "township_news": "The Township's news releases."}),
    ("Meetings, measures and votes", {
        "meetings": "Meeting dates.", "board_meetings": "The Board's meetings and which papers are online.",
        "agenda_items": "Numbered items on each agenda.", "ordinance_headers": "Ordinances with their introduction, hearing and adoption dates.",
        "ordinance_notices": "The Clerk's legal notices of ordinances.",
        "votes": "The vote ledger: one row per commissioner per roll call. `vote` is AYE, NAY, ABSTAIN or ABSENT.",
        "spoken_votes": "Votes as read from transcripts, before they are settled against signed forms.",
        "vote_exceptions": "Doubts and partial abstentions attached to a vote.", "vote_words": "What was said at an abstention or a vote against."}),
    ("People on the Board and in office", {
        "member_terms": "Each commissioner's time on the Board.", "member_offices": "Departments and Mayor's terms.",
        "member_history": "Earlier service, as said at meetings.", "township_roster": "The Township's list of commissioners and mayors since 1912.",
        "appointments": "Who was appointed to which post, by which vote.", "audit_officials": "Officials listed in each audit.",
        "election_contests": "Commission elections.", "election_results": "Votes for each candidate."}),
    ("Money", {
        "bill_lists": "Each bill list and whether its lines add up to the printed total.", "payments": "Bill-list lines: payee, purpose, amount.",
        "vendor_totals": "The best-paid firms, with all spellings of a name together.", "budget_levy": "The tax levy by year.",
        "budget_levy_cap": "How each year's levy met the State cap.", "tax_levy_split": "The Township's, schools' and county's shares.",
        "audit_recommendations": "Auditors' recommendations.", "audit_corrective_action": "The Township's responses."}),
    ("Contracts, sales and licences", {
        "contract_notices": "The Clerk's notices of contracts, change orders and surplus sales.", "bid_actions": "Bids received, awarded or rejected.",
        "change_orders": "Change orders with running totals.", "change_order_lists": "The yearly lists of change orders over 20 percent.",
        "change_order_list_pages": "Where those lists were looked for.", "property_deals": "Property and surplus sales.",
        "deal_quotes": "What was said about a deal.", "licence_transfers": "Liquor licences that changed hands."}),
    ("Businesses and the people behind them", {
        "business_entities": "One row per business.",
        "business_principals": "Owners, officers, agents, signatories and licence holders, each with file, page and words.",
        "address_clusters": "Addresses or registered agents that two or more businesses share.",
        "ownership_filings": "Ownership forms filed with the Township, and resolutions that mention a firm's certification.",
        "ownership_imports": "Rows of the exports described in `data/outside/README.md`.",
        "people_names": "Everyone the records name in a stated role, one row per person and role.",
        "business_owners": "Hand-read source rows for owners and officers; `business_principals` includes them.",
        "recurring_names": "Firms that recur, with payments, votes and gifts side by side."}),
    ("Campaign money and disclosures", {
        "campaign_contributions": "ELEC's itemized contributions.", "campaign_finance": "ELEC's totals for each campaign.",
        "campaign_filings": "ELEC's list of reports filed.", "campaign_vendor_matches": "Givers whose name matches a payee.",
        "named_person_gifts": "Givers whose name matches an official or a business owner.",
        "disclosure_files": "The disclosure PDFs imported.", "disclosure_statements": "One row per Financial Disclosure Statement.",
        "disclosure_positions": "Posts listed on each statement.",
        "disclosure_items": "Income, gifts, business interests and property listed on each statement."}),
    ("Land-use boards", {
        "pb_meetings": "Planning Board meetings.", "pb_member_records": "Attendance and votes there of the Mayor and the commissioner member.",
        "land_use_items": "Planning Board and Zoning Board matters and outcomes.", "land_use_votes": "Each board member's vote.",
        "land_use_appearances": "Applicants, lawyers and experts who appeared.", "zoning_entries": "Zoning Board decisions.",
        "board_mentions": "Where other boards' records mention the commissioners."}),
    ("Law", {
        "law_sources": "Where the law text came from.", "law_sections": "New Jersey statutes and rules.", "law_history": "When each was enacted or amended.",
        "law_changes": "Changes since the last import.", "law_citations": "Laws cited in Township pages."}),
)


def provenance(table: str) -> str:
    if table in OUTSIDE_TABLES:
        return f"outside record: {OUTSIDE_TABLES[table]}"
    if table in MIXED_TABLES:
        return f"both: {MIXED_TABLES[table]}"
    return "official Township record"


def column_notes(sql: str, columns: list[str]) -> dict[str, str]:
    """The comments in a CREATE TABLE: each belongs to the last column named on its line, or runs on from the line above."""
    notes: dict[str, str] = {}
    last = None
    for line in sql.split("\n"):
        code, _, words = line.partition("--")
        named = [w for w in re.findall(r"\w+", code) if w in columns]
        if named:
            last = named[-1]
        if words.strip() and last and (named or not code.strip()):
            notes[last] = f"{notes.get(last, '')} {words.strip()}".strip()
    return notes


def build(conn: sqlite3.Connection) -> str:
    sql = {n: s for n, s in conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE "
                                         "'chunks_fts_%'")}
    known = {t for _, ts in GROUPS for t in ts}
    out = ["# Database schema\n", "`data/boc.sqlite3`. Written by `python boc_schema_doc.py` from the live database; don't edit it by hand.\n",
           "**Provenance.** Each table holds official Township records, outside records, or both. Queries may join them, and every answer shows the "
           "label. *Outside record* means the row doesn't come from a Township document. A name that matches across two records isn't "
           "proof that both mean the same person or firm.\n",
           "**Reading.** The agent opens the database read-only and runs only `SELECT`.\n",
           "**Adding tables.** Use `CREATE TABLE IF NOT EXISTS`. Give each fact a `source_file`, a `page_number` and its words.\n"]
    groups = [*GROUPS, ("Not described yet", {t: "" for t in sorted(sql.keys() - known)})]
    for title, tables in groups:
        tables = {t: d for t, d in tables.items() if t in sql}
        if not tables:
            continue
        out.append(f"\n## {title}\n")
        for t, about in tables.items():
            cols = conn.execute(f'PRAGMA table_info("{t}")').fetchall()
            notes = column_notes(sql[t] or "", [c[1] for c in cols])
            out.append(f"\n### `{t}`\n\n{about} Provenance: {provenance(t)}.\n\n| Column | Type | Note |\n|---|---|---|")
            out += [f"| `{c[1]}` | {c[2] or 'any'}{', key' if c[5] else ''} | {notes.get(c[1], '').replace('|', chr(92) + '|')} |" for c in cols]
    return "\n".join(out) + "\n"


def main() -> None:
    path = Path(__file__).resolve().parent / "docs" / "schema.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(build(connect()), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
