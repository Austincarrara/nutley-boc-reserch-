"""Reading a user-supplied ELEC campaign-finance summary (.docx) into per-election rows."""
import zipfile

from boc_campaign import page_texts, parse_campaign_document

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _p(text: str, style: str = "") -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"


def _tbl(rows: list[list[str]]) -> str:
    return "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{_p(c)}</w:tc>" for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def _docx(tmp_path, master_contrib: str) -> str:
    body = "".join([
        _p("Nutley Board of Commissioners - NJ ELEC Campaign Finance History", "Title"),
        _p("Overview &amp; Methodology", "Heading2"), _p("Compiled from ELEC summaries."),
        _p("Master Summary", "Heading2"),
        _tbl([["Commissioner", "ELEC Years Covered", "Total Reported Contributions", "Total Reported Expenses"],
              ["Commissioner Mauro G. Tucci", "2020-2024", master_contrib, "$216,156.28"]]),
        _p("5. Commissioner Mauro G. Tucci (ELEC Name: TUCCI, MAURO G)", "Heading2"),
        _p("2024 Municipal - May (Nutley Town | Municipal Office | Nonpartisan)", "Heading3"),
        _p("ELEC Summary (eid=414626) | Total Contributions: $47,870.00 | Total Expenses: $129,236.91"),
        _tbl([["Date Received", "Report Type", "Period", "Amendment #"], ["08/10/2020", "D-1", "0", "0"],
              ["10/10/2024", "R-1", "7", "0"]]),
        _p("2020 Municipal - May (Nutley Town | Municipal Office | Nonpartisan)", "Heading3"),
        _p("ELEC Summary (eid=366883) | Total Contributions: $36,675.00 | Total Expenses: $86,919.37"),
        _tbl([["Date Received", "Report Type", "Period", "Amendment #"], ["06/28/2016", "D-1", "0", "0"]]),
        _p("6. Additional Public Resources", "Heading2"),
        _p("Deeper NJ ELEC Campaign Finance Records", "Heading3"),
    ])
    path = tmp_path / "elec.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
    return path


def test_elections_filings_and_sections(tmp_path):
    doc = parse_campaign_document(_docx(tmp_path, "$84,545.00"))
    assert [(e.member_key, e.election, e.elec_eid, e.total_contributions, e.total_expenses, len(e.filings))
            for e in doc.elections] == [("TUCCI", "2024 Municipal - May", "414626", 47870.0, 129236.91, 2),
                                        ("TUCCI", "2020 Municipal - May", "366883", 36675.0, 86919.37, 1)]
    e = doc.elections[0]
    assert (e.person, e.elec_name, e.jurisdiction, e.party, e.page_number) == (
        "Mauro G. Tucci", "TUCCI, MAURO G", "Nutley Town", "Nonpartisan", 3)
    assert [f.date_received for f in e.filings] == ["2020-08-10", "2024-10-10"]
    assert e.quote.startswith("ELEC Summary (eid=414626)")
    pages = page_texts(doc.blocks)
    assert sorted(pages) == [1, 2, 3, 4] and e.quote in pages[3]          # one "page" per section, quotable
    assert "Deeper NJ ELEC" not in {x.election for x in doc.elections}    # a resources heading is not an election
    assert doc.total_mismatches() == []


def test_summary_table_that_does_not_add_up_is_reported(tmp_path):
    doc = parse_campaign_document(_docx(tmp_path, "$90,000.00"))
    assert doc.total_mismatches() == ["TUCCI: summary table 90000.0/216156.28, elections add up to 84545.0/216156.28"]


# --- ELEC's itemized contributions export (.xlsx) ---------------------------------------------------------------
import sqlite3  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import boc_campaign  # noqa: E402
from boc_campaign import CAMPAIGN_SCHEMA, read_xlsx_rows, store_contributions  # noqa: E402
from boc_db import SCHEMA  # noqa: E402
from boc_members import MEMBER_SCHEMA  # noqa: E402
from boc_payments import PAYMENTS_SCHEMA  # noqa: E402

_HEAD = ["IsIndividual", "FirstName", "MI", "LastName", "Suffix", "NonIndName", "EmpName", "OccupationName",
         "ContributorType", "ContributionType", "ContributionDate", "ContributionAmount", "EntityName", "Location",
         "ElectionYear", "EID"]


def _xlsx(tmp_path, rows: list[list[object]]) -> str:
    """A one-sheet workbook: header via shared strings, text cells inline, numbers as numbers."""
    shared = _HEAD
    sst = ("<sst xmlns=\"http://schemas.openxmlformats.org/spreadsheetml/2006/main\">"
           + "".join(f"<si><t>{h}</t></si>" for h in shared) + "</sst>")

    def col(i: int) -> str:
        return chr(65 + i) if i < 26 else "A" + chr(65 + i - 26)

    xml_rows = ["<row r=\"1\">" + "".join(f"<c r=\"{col(i)}1\" t=\"s\"><v>{i}</v></c>" for i in range(len(shared))) + "</row>"]
    for n, r in enumerate(rows, start=2):
        cells = []
        for i, v in enumerate(r):
            if v == "":
                continue
            if isinstance(v, (int, float)):
                cells.append(f"<c r=\"{col(i)}{n}\"><v>{v}</v></c>")
            else:
                cells.append(f"<c r=\"{col(i)}{n}\" t=\"inlineStr\"><is><t>{v}</t></is></c>")
        xml_rows.append(f"<row r=\"{n}\">" + "".join(cells) + "</row>")
    sheet = ("<worksheet xmlns=\"http://schemas.openxmlformats.org/spreadsheetml/2006/main\"><sheetData>"
             + "".join(xml_rows) + "</sheetData></worksheet>")
    path = tmp_path / "1a2b3c4d-contributions.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", sst)
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    return path


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + MEMBER_SCHEMA + PAYMENTS_SCHEMA + CAMPAIGN_SCHEMA)
    conn.execute("INSERT INTO member_terms VALUES ('TUCCI', 'Mauro G. Tucci', NULL, NULL, 'm.pdf', 1, 'q')")
    for line, vendor, amount in ((1, "ACME PAVING CO", 30000.0), (2, "ACME PAVING COMPANY", 12000.0),
                                 (3, "JOHN Q PUBLIC", 50.0), (4, "TOWNSHIP OF NUTLEY", 99.0)):
        conn.execute("INSERT INTO payments (source_file, page_number, line_no, meeting_date, vendor, vendor_key, amount, "
                     "check_note, raw_line) VALUES ('b.pdf', 1, ?, '2024-03-05', ?, ?, ?, '', '')",
                     (line, vendor, vendor, amount))
    conn.execute("INSERT INTO agenda_items VALUES ('a.pdf', 1, '2024-03-05', 'RES 70-24', 'resolution', NULL, "
                 "'Award of non-fair and open contract to Acme Paving Co. / Road resurfacing')")
    return conn


def test_contributions_import_matches_payees_by_name(tmp_path, monkeypatch):
    monkeypatch.setattr(boc_campaign, "get_settings", lambda: SimpleNamespace(data_dir=tmp_path))
    path = _xlsx(tmp_path, [
        ["N", "", "", "", "", "ACME PAVING CO INC", "", "", "BUSINESS/CORP", "MONETARY", 45200, 500, "TUCCI, MAURO G",
         "NUTLEY TOWN", 2024, 414626],
        ["Y", "JOHN", "Q", "PUBLIC", "", "", "ACME PAVING", "ESTIMATOR", "INDIVIDUAL", "MONETARY", 45201, 250.0,
         "TUCCI, MAURO G", "NUTLEY TOWN", 2024, 414626],
        ["Y", "JANE", "", "ROE", "", "", "TOWNSHIP OF NUTLEY", "CLERK", "INDIVIDUAL", "MONETARY", 45202, 100,
         "TUCCI, MAURO G", "NUTLEY TOWN", 2024, 414626],
    ])
    assert read_xlsx_rows(path)[1][1][5] == "ACME PAVING CO INC"
    conn = _db()
    got = store_contributions(conn, path)
    assert got == {"contributions": 3, "rows_without_member": 0, "vendor_matches": 3}
    assert store_contributions(conn, path) == {"skipped_duplicate": 1}
    # each spreadsheet row is a citable "page" showing the values as the sheet displays them
    assert conn.execute("SELECT text FROM pages WHERE page_number = 2").fetchone()[0].startswith(
        "N |  |  |  |  | ACME PAVING CO INC |") and "2023-10-01 | 500 | TUCCI, MAURO G" in \
        conn.execute("SELECT text FROM pages WHERE page_number = 2").fetchone()[0]
    rows = {(b, k, ind): (paid, res) for b, k, ind, paid, res in conn.execute(
        "SELECT match_basis, name_key, individual, paid, resolutions FROM campaign_vendor_matches")}
    # the firm itself, its employee (by employer), and a private person's own name; never the Township as employer
    assert rows[("contributor", "ACMEPAVING", 0)] == (42000.0, "RES 70-24 (2024-03-05)")
    assert rows[("employer", "ACMEPAVING", 0)][0] == 42000.0
    assert rows[("contributor", "JOHNPUBLIC", 1)][0] == 50.0
    assert not [k for (_, k, _) in rows if "NUTLEY" in k]
