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


def test_levy_prefers_the_full_figure_over_a_truncated_reading():
    """OCR drops a leading digit ('3,377,892.46' for '43,377,892.46'); the truncated reading agrees with the
    full one and must not win by being repeated."""
    from boc_finance import levy_from_pages
    pages = [(37, "Local Tax for Municipal Purposes 07-190 3,377,892.46 42,043,801.46"),
             (99, "(a) $3,377,892.46 (item 2 below) for municipal purposes"),
             (100, "RAISED BY TAXATION FOR MUNICIPAL PURPOSED (Item 6(a), Sheet 11) 07-190 $ 43,377,892.46")]
    amount, page, quote, reads = levy_from_pages(pages)
    assert amount == 43377892.46 and page == 100 and reads == 3
    assert quote.endswith("07-190 $ 43,377,892.46")


def test_levy_read_from_the_adoption_resolution():
    from boc_finance import levy_from_pages
    got = levy_from_pages([(66, "authorization of the amount of: (a) $40,597,138.75 (item 2 below) for "
                                "municipal purposes and (b) $ (item 3 below) for school purposes")])
    assert got == (40597138.75, 66, "(a) $40,597,138.75 (item 2 below) for municipal purposes", 1)
    assert levy_from_pages([(1, "Minimum Library Tax 07-192 1,709,867.50")]) is None


def test_levy_cap_sheet_read_from_two_column_layout():
    from boc_finance import levy_cap_from_pages
    sheet = ("2024 LEVY CAP CALCULATION\n"
             "      Allowable Health Insurance Costs Increase         432,967.00\n"
             "  Prior Year Amount to be Raised by Taxation    42,043,801.46     Levy CAP Bank Applied     1,779,356.64\n"
             "  Less:            MAXIMUM ALLOWABLE AMOUNT TO BE RAISED BY TAXATION                42,828,417.20\n"
             "      Plus 2% CAP Increase      838,676.03\n"
             "  ADJUSTED TAX LEVY    42,772,477.49      OVER OR (UNDER) 2% LEVY CAP       (0.00)\n")
    page, got = levy_cap_from_pages(["cover page", sheet])
    assert page == 2
    assert got == {"two_percent_increase": 838676.03, "health_insurance_exclusion": 432967.0,
                   "cap_bank_applied": 1779356.64, "maximum_allowable": 42828417.2, "over_under_cap": -0.0}
    assert levy_cap_from_pages(["no cap sheet here"]) is None


def test_tax_split_read_from_old_and_new_statement_layouts():
    from boc_finance import tax_split_from_pages
    old = ("   Total Amount to be Raised by Taxation            80107-          38,121,037.00     40,440,314.43\n"
           "          Local District School Tax                                 80109-00     51,689,491.00   xxxxxxx\n"
           "       County Taxes                                                80003-01       xxxxxxx\n"
           "          County Taxes                                              80111-00     17,612,513.14   xxxxxxx\n")
    sheet22 = "Sc.        Total 2015 Tax Levy                       82106-00    $        107,713,131.97\n"
    got = tax_split_from_pages(["cover", old, sheet22])
    assert got == {"municipal_and_library": (38121037.0, 2), "school_tax": (51689491.0, 2),
                   "county_tax": (17612513.14, 2), "total_levy": (107713131.97, 3)}
    new = "   5c. Total 2024 Tax Levy                                       $     130,907,768.69\n"
    assert tax_split_from_pages([new])["total_levy"] == (130907768.69, 1)


def test_levy_read_from_the_summary_page_even_when_the_scan_garbles_it():
    """The budget's summary page: '(a) Local Tax for Municipal Purposes Including Reserve for Uncollected Taxes
    (Item 6(a), Sheet 11) 40,152,370.40'; the 2018 introduced budget's scan keeps only part of the label."""
    from boc_finance import levy_from_pages
    garbled = ("Local Tax for Munic lncludi Reserve for Uncollected Taxes a , Sheet I { 40,152,370.40 "
               "Addition to Local District School Ta")
    assert levy_from_pages([(4, garbled)])[:2] == (40152370.40, 4)
    clean = "Reserve for Uncollected Taxes {Item 6(a), Sheet 11) 37,356,357.00 {b) Addition to Local District School"
    assert levy_from_pages([(4, clean)])[0] == 37356357.00
    # the reserve line on the same page is not the levy
    assert levy_from_pages([(4, "3. Reserve for Uncollected Taxes (Item M, Sheet 29)- Based on Estimated 96.27% "
                                "Percent of Tax Collections 4,364,696.00")]) is None


def test_levy_from_a_user_friendly_budget_needs_both_current_year_columns():
    from boc_finance import levy_from_ufb
    scan = ("07 Local Tax for Municipal Purposes -4.1901 ($1.753.864.83) $41.906.235.23 $40.1 52-370.40 "
            "$40.152.370.40\n07 Minimum Librarv Tax 1.8501 $22.4ss.29")
    amount, page, quote, reads = levy_from_ufb([(3, scan)])
    assert (amount, page, reads) == (40152370.40, 3, 2) and quote.endswith("$40.152.370.40")
    clean = ("07 Local Tax for Municipal Purposes -3.04% ($1,215,362.32) $39,923,737.01 $38,708,374.69 "
             "$38,708,374.69 $0.00 $0.00")
    assert levy_from_ufb([(3, clean)])[0] == 38708374.69
    # the two current-year columns disagree (a misread digit): no figure
    assert levy_from_ufb([(3, "Local Tax for Municipal Purposes -3.04% ($1,215,362.32) $39,923,737.01 "
                              "$38,708,374.69 $38,708,874.69 $0.00 $0.00")]) is None


def test_user_friendly_budget_only_fills_a_year_without_a_full_budget(tmp_path, monkeypatch) -> None:
    import sqlite3
    from types import SimpleNamespace

    import boc_finance

    monkeypatch.setattr(boc_finance, "get_settings", lambda: SimpleNamespace(pdf_dir=str(tmp_path)))
    conn = sqlite3.connect(":memory:")
    conn.executescript("CREATE TABLE processed_files (source_file TEXT, title TEXT, document_type TEXT);"
                       "CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT, ocr INTEGER);")
    conn.executemany("INSERT INTO processed_files VALUES (?, ?, 'financial')", [
        ("b2017.pdf", "2017 Adopted Municipal Budget"), ("u2017.pdf", "2017 Adopted User Friendly Municipal Budget"),
        ("u2018.pdf", "2018 Adopted User Friendly Budget")])
    row = "Local Tax for Municipal Purposes -1% ($1.00) $1,000,000.00 {v} {v} $0.00"
    conn.executemany("INSERT INTO pages VALUES (?, ?, ?, 0)", [
        ("b2017.pdf", 19, "a) Local Tax for Municipal Purposes 07-190 38,708,374.69 37,687,738.87"),
        ("u2017.pdf", 3, row.format(v="$39,436,279.69")), ("u2018.pdf", 3, row.format(v="$40,152,370.40"))])
    boc_finance.init_schema(conn)
    with conn:
        assert boc_finance.rebuild_levy(conn) == 2
    got = conn.execute("SELECT budget_year, stage, amount, source_file FROM budget_levy ORDER BY 1").fetchall()
    assert got == [(2017, "adopted", 38708374.69, "b2017.pdf"), (2018, "adopted", 40152370.40, "u2018.pdf")]
