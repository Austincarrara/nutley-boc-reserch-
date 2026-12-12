"""Township finance records: finance-page links, and what boc_finance reads from an audit."""
from boc_finance import corrective_action, member_key, officials_in_office, summary_of_recommendations
from boc_models import DocumentType
from boc_scrape import finance_docs_from_html

TOC = ("TABLE OF CONTENTS\nPART III - Comments and Recommendations Page\n"
       "  Comments and Recommendations 15-19\n  Summary of Recommendations 20\n")
SUMMARY = ("TOWNSHIP OF NUTLEY\nSUMMARY OF RECOMMENDATIONS\nIt is recommended that:\n"
           " 1. The Township review older appropriated grant reserves for recognition.\n"
           " 2. That management continue to monitor all transactions and ensure proper record retention and\n"
           "    adherence to public contracts law.\n ********\n")
NONE = "SUMMARY OF RECOMMENDATIONS\nIt is recommended that:\nNONE\n* * * * * *\n"
CAP = ("Corrective Action Plan\nThe Township has initiated a corrective action plan to resolve comments and "
       "recommendations from the 2024 audit report. Prior year recommendation 1 has been resolved.\n\n19\n")
OFFICIALS = """OFFICIALS IN OFFICE AND SURETY BONDS
YEAR ENDED DECEMBER 31. 2012
The following officials were in office during the period under audit:
                                                                   Amount of
        Name                              Title                       Bond
Alphonse Petracco          Mayor (from 05/08/12), Director of Public Safety
Mauro G. Tucci             Mayor (from 01/31/12 to 05/08/12),
                             Director of Parks and Public Property
Joanne Cocchiola           Magistrate (from 01/31/12)              (B)
Kevin Harkins              Township Attorney
(A) Surety bond coverage is provided as follows:
"""


def test_summary_skips_table_of_contents_and_reads_items() -> None:
    pn, items = summary_of_recommendations([(5, TOC), (20, SUMMARY)])
    assert pn == 20
    assert [i for i, _ in items] == ["1", "2"]
    assert items[1][1] == ("That management continue to monitor all transactions and ensure proper record "
                           "retention and adherence to public contracts law.")


def test_summary_none_is_kept_as_the_auditors_word() -> None:
    assert summary_of_recommendations([(5, TOC), (165, NONE)]) == (165, [("", "NONE")])


def test_corrective_action_paragraph() -> None:
    pn, text = corrective_action([(19, CAP)])
    assert pn == 19 and text.startswith("The Township has initiated a corrective action plan")
    assert text.endswith("has been resolved.")


def test_officials_schedule_rows_wrapped_titles_and_commissioner_keys() -> None:
    pn, rows = officials_in_office([(3, "Officials in Office and Surety Bonds 1"), (90, OFFICIALS)])
    assert pn == 90
    assert [r[0] for r in rows] == ["Alphonse Petracco", "Mauro G. Tucci", "Joanne Cocchiola", "Kevin Harkins"]
    assert rows[1][1] == "Mayor (from 01/31/12 to 05/08/12), Director of Parks and Public Property"
    assert rows[2][2] == "(B)"
    assert member_key(*rows[0][:2]) == "PETRACCO"
    assert member_key(*rows[2][:2]) is None           # a magistrate is not a commissioner
    assert member_key(*rows[3][:2]) is None
    assert member_key("John V. Kelly, III", "Mayor, Director of Public Affairs") == "KELLY"
    assert member_key("Dr. Joseph P. Scarpelli", "Director of Public Works") == "SCARPELLI"


def test_finance_links_use_the_file_name_when_the_link_text_lost_its_year() -> None:
    page = ('<a href="/media/Budget/2021 Adopted User Friendly Budget.pdf">021 Adopted User Friendly Budget</a>'
            '<a href="https://evogov.s3.amazonaws.com/media/20/media/4111.pdf">2009 Audit</a>'
            '<a href="/media/Budget/2021 Adopted User Friendly Budget.pdf">again</a>'
            '<a href="/news/budget-hearing">not a document</a>')
    docs = finance_docs_from_html(page, "Budget and Financial Documents")
    assert [d.title for d in docs] == ["2021 Adopted User Friendly Budget", "2009 Audit"]
    assert all(d.doc_type is DocumentType.FINANCIAL and d.meeting_date is None and d.source == "finance" for d in docs)
    tallies = finance_docs_from_html('<a href="/media/Bid Results/Tree Removal.pdf">Tree Removal Services</a>',
                                     "Bid Notices (bid results)")
    assert tallies[0].title == "Bid tally - Tree Removal Services"


def test_rebuild_keeps_rows_when_the_pdf_is_absent(tmp_path, monkeypatch) -> None:
    """The weekly GitHub run restores only the database: an audit already read must not be re-read without its
    PDF (the officials' columns need the page layout), but a new audit is still read from its stored text."""
    import sqlite3
    from types import SimpleNamespace

    import boc_finance

    monkeypatch.setattr(boc_finance, "get_settings", lambda: SimpleNamespace(pdf_dir=str(tmp_path)))
    conn = sqlite3.connect(":memory:")
    conn.executescript("CREATE TABLE processed_files (source_file TEXT, title TEXT, document_type TEXT);"
                       "CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT, ocr INTEGER);")
    conn.execute("INSERT INTO processed_files VALUES ('a2012.pdf', '2012 Audit', 'financial')")
    conn.executemany("INSERT INTO pages VALUES ('a2012.pdf', ?, ?, 0)", [(3, TOC), (69, OFFICIALS), (146, SUMMARY)])
    first = boc_finance.rebuild(conn)
    assert first["officials"] == 4 and first["recommendations"] == 2 and first["kept"] == 0
    conn.execute("UPDATE audit_officials SET title = 'kept as read' WHERE line_no = 1")
    second = boc_finance.rebuild(conn)
    assert second["kept"] == 1
    assert conn.execute("SELECT title FROM audit_officials WHERE line_no = 1").fetchone()[0] == "kept as read"
    assert boc_finance.rebuild(conn, force=True)["officials"] == 4
    assert conn.execute("SELECT title FROM audit_officials WHERE line_no = 1").fetchone()[0].startswith("Mayor")
