"""Bill-list parser: columns, totals, reconciliation (layout text modeled on the 2025 lists)."""
from boc_payments import parse_layout_pages, vendor_key

HEADER = ("                                                                                    PARKS &      WATER &\n"
          "                                    PUBLIC      REVENUE &      PUBLIC      PUBLIC        PUBLIC       SEWER\n"
          "       PO #               VENDOR   AFFAIRS       FINANCE       SAFETY      WORKS       PROPERTY      UTILITY       TOTALS\n")


def _line(po: str, vendor: str, cols: dict[int, str], total: str) -> str:
    """Right-align each amount under its column label's end (as pdftotext -layout does)."""
    ends = {0: 43, 1: 57, 2: 70, 3: 82, 4: 97, 5: 110}
    s = f"{po:<14}{vendor}"
    for i in sorted(cols):
        s = s.ljust(ends[i] - len(cols[i])) + cols[i]
    return s.ljust(124 - len(total)) + total


def test_columns_totals_and_reconciliation():
    lines = [
        "                    TOWNSHIP OF NUTLEY\n                         BILL LIST\n                       JULY 1, 2025\n",
        HEADER,
        _line("24-03966", "THOMAS GRECO PUBLISHING", {0: "1,350.00", 1: "1,350.00"}, "2,700.00"),
        _line("25-00890", "777 NUTLEY,LLC", {1: "425,000.00"}, "425,000.00"),
        _line("25-02057", "T/N PAYROLL AGENCY ACCOUNT", {1: "43,860.06", 5: "5,403.04"}, "49,263.10"),
        _line("", "TREASURER SCHOOL MONEY", {1: "2,000.00"}, "2,000.00"),
        "                                   Sub Total      3,000.00\n",
        "             BILL LIST DEPARTMENT TOTALS:   1,350.00   472,210.06   0.00   0.00   0.00   5,403.04   478,963.10\n",
        "                      REGULAR PAYROLL - JUNE 20, 2025\n",
        "                      REGULAR PAYROLL TOTAL:        980,656.99\n",
        "                      OVERTIME PAYROLL TOTAL:        52,889.23\n",
        "                      TOTAL PAYROLL:              1,033,546.22\n",
        "                      GRAND TOTAL:                1,512,509.32\n",
    ]
    bl = parse_layout_pages(["\n".join(x.rstrip("\n") for x in lines)], "t.pdf")
    assert str(bl.list_date) == "2025-07-01"
    assert [p.vendor for p in bl.lines] == ["THOMAS GRECO PUBLISHING", "777 NUTLEY,LLC", "T/N PAYROLL AGENCY ACCOUNT",
                                            "TREASURER SCHOOL MONEY"]
    greco, nutley, payroll, school = bl.lines
    assert greco.by_department == {"public_affairs": 1350.0, "revenue_finance": 1350.0}
    assert nutley.po_number == "25-00890" and nutley.amount == 425000.0
    assert payroll.by_department == {"revenue_finance": 43860.06, "water_sewer_utility": 5403.04}
    assert school.po_number is None
    assert bl.stated_total == 478963.10 and bl.status == "reconciled"     # 'Sub Total' is not a payment
    assert (bl.regular_payroll, bl.overtime_payroll, bl.total_payroll, bl.grand_total) == (
        980656.99, 52889.23, 1033546.22, 1512509.32)


def test_totals_column_lost_in_scan_and_ocr_noise():
    """2016-04-19: the departments line has no total (and '25,697.821' carries a stray digit)."""
    text = "\n".join([
        HEADER,
        _line("16-00001", "ACME PAVING", {3: "3,506,293.85"}, "3,506,293.85"),
        "   BILL LIST DEPT TOTALS: 167,772.07 3,198,306.80 33,689.31 25,697.821 80,827.85",
    ])
    bl = parse_layout_pages([text], "t.pdf")
    assert bl.stated_total == 3506293.85 and bl.total_note == "stated_total_from_departments"
    assert bl.status == "reconciled"


def test_unreconciled_list_is_flagged():
    text = "\n".join([HEADER, _line("16-00002", "ACME", {1: "100.00"}, "100.00"),
                      "   BILL LIST DEPARTMENT TOTALS: 0.00 250.00 0.00 0.00 0.00 0.00 250.00"])
    assert parse_layout_pages([text], "t.pdf").status == "unreconciled"


def test_vendor_key_groups_spellings():
    assert vendor_key("777NUTLEY,LLC") == vendor_key("777 NUTLEY, LLC") == "777NUTLEYLLC"


def test_ocr_totals_line_unicode_po_and_specks():
    """An OCR'd 'Bll UST DEPT. TOTALS' line is the list total, not a payment; a P.O. printed with a Unicode hyphen
    is still a P.O.; specks before a payee's name are dropped."""
    from boc_payments import parse_layout_pages
    page = ("BILL LIST - NOVEMBER 8, 2017\n"
            "22\u201000010 TREASURER OF SCHOOL MONEY ACCT          1,000.00      1,000.00\n"
            "!COUNTY ESSEX NJ                                          500.00        500.00\n"
            "}16-01535 |LOUISE ARGIERI                                 200.00        200.00\n"
            "Bll UST DEPT. TOTALS                     1,500.00                     1,500.00\n")
    bl = parse_layout_pages([page], "x.pdf")
    assert [(ln.po_number, ln.vendor, ln.amount) for ln in bl.lines] == [
        ("22-00010", "TREASURER OF SCHOOL MONEY ACCT", 1000.0), (None, "COUNTY ESSEX NJ", 500.0),
        ("16-01535", "LOUISE ARGIERI", 200.0)]
    assert bl.stated_total == 1500.0 and bl.status == "unreconciled"     # the totals line printed 1,500.00
    fixed = page.replace("Bll UST DEPT. TOTALS", "DEPT. BILL LIST TOTALS").replace("1,500.00", "1,700.00")
    assert parse_layout_pages([fixed], "y.pdf").status == "reconciled"


def test_misread_po_numbers_and_ruled_lines():
    """OCR'd P.O. numbers with an extra digit, a stray mark, or table rules read as 'I' are not part of the name."""
    from boc_payments import parse_layout_pages
    page = ("BILL LIST - JULY 18, 2017\n"
            "169-01847 TURNOUT UNIFORMS                                267.99        267.99\n"
            "16-016101| WASTE MANAGEMENT NJ                            100.00        100.00\n"
            "19-03586__ THE SHADE TREE DEPARTMENT LLC                   50.00         50.00\n"
            "120-00110 _/ MINITMAN IND                                  10.00         10.00\n"
            "I17-00758 IMILLENIM STRATEGIES I I                      3,333.00      3,333.00\n"
            "I 17-02253 LILLIAN ZHANG I I                              1,237.36      1,237.36\n"
            "INUTLEY CAR WASH I I I                                     12.00         12.00\n"
            "I  17-02151 MICHAEL PADILLA                                 9.00          9.00\n"
            "777 NUTLEY,LLC                                             25.00         25.00\n")
    got = [(ln.po_number, ln.vendor) for ln in parse_layout_pages([page], "x.pdf").lines]
    assert got == [(None, "TURNOUT UNIFORMS"), (None, "WASTE MANAGEMENT NJ"),
                   ("19-03586", "THE SHADE TREE DEPARTMENT LLC"), (None, "MINITMAN IND"),
                   ("17-00758", "MILLENIM STRATEGIES"), ("17-02253", "LILLIAN ZHANG"), (None, "NUTLEY CAR WASH"),
                   ("17-02151", "MICHAEL PADILLA"), (None, "777 NUTLEY,LLC")]


def test_attachment_titles_classify_bill_lists_and_reports() -> None:
    """Early-2021 bill lists and department reports were posted as 'attachments'; the title decides their type."""
    from boc_models import DocumentType
    from boc_scrape import classify

    assert classify("attachment", "BOC Bill List - 1-5-21.pdf") is DocumentType.BILL_LIST
    assert classify("attachment", "Code Enforcement - 2020 Annual Report.pdf") is DocumentType.REPORT
    assert classify("attachment", "BOC Ord 3509 Adopt.pdf") is DocumentType.ORDINANCE
    assert classify("attachment", "Diamond Springs Redevelopment Plan 07.19.22.pdf") is DocumentType.ATTACHMENT
    assert classify("attachment", "2025 Municipal Budget Presentation.pdf") is DocumentType.ATTACHMENT
