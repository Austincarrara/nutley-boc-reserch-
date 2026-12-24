"""Bill lists -> payments ledger.

At every regular meeting the Board approves the bill list ("Move the bills."). Each list names purchase orders
(PO), the vendor, the amount charged to each department and a line total, then a 'BILL LIST DEPARTMENT TOTALS'
line and the payroll totals. This module reads the list's layout text (``pdftotext -layout`` keeps the columns),
assigns each amount to the department whose column it sits under, and checks the parsed lines against the list's
own department-totals line, so a figure from the ledger can be trusted only as far as the list reconciles.

Every row keeps ``source_file``, ``page_number`` and the verbatim ``raw_line`` it came from.
"""
from __future__ import annotations

import csv
import datetime as dt
import difflib
import logging
import re
import sqlite3
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

# Column labels on the header line, in page order, and the payments column each one fills.
_COLUMNS = (("AFFAIRS", "public_affairs"), ("FINANCE", "revenue_finance"), ("SAFETY", "public_safety"),
            ("WORKS", "public_works"), ("PROPERTY", "parks_property"), ("UTILITY", "water_sewer_utility"),
            ("TOTALS", "total"))
DEPARTMENT_FIELDS = tuple(f for _, f in _COLUMNS if f != "total")

# Scanned lists carry OCR noise after the cents ('25,697.821', '2,526.50j'): cents are always two digits, so a
# figure ends there whatever follows.
_AMOUNT = re.compile(r"(?<![\d,.])\(?-?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}\)?")
_PO = re.compile(r"^\s*(\d{2}-\d{5})(?!\d)")
# a P.O. number OCR misread ('169-01847', '16-016101|', '16-01546_JO-ELENA'): not trusted as a P.O., but not the name
_PO_GARBLED = re.compile(r"^\s*\d{2,3}-\d{4,6}(?:\.\d)?[\s|_\[\]/]*(?=[A-Za-z\[(])")
# a table rule OCR'd as a letter before the P.O. ('I17-00758 IMILLENIM STRATEGIES I I'): the rule recurs at the name
_RULE_BEFORE_PO = re.compile(r"^[Il|]\s*(?=\d{2}-\d{5}(?!\d))")
_HEADER = re.compile(r"\bVENDOR\b.*\bTOTALS?\b", re.I)
# the list total: 'BILL LIST DEPT. TOTALS', OCR'd 'Bll UST DEPT. TOTALS', 'DEPT. BILL LIST TOTALS'
_DEPT_TOTALS = re.compile(r"\bDEP(?:ARTMEN)?T\.?\s*(?:BILL\s+LIST\s+)?TOTALS\b", re.I)
_DASHES = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2212"})   # '22‐00010' printed with a Unicode hyphen
_PAYROLL_START = re.compile(r"^\s*(?:REGULAR\s+PAYROLL|TOTAL\s+PAYROLL|GRAND\s+TOTAL|deducted\s+for)", re.I)
_NOT_A_PAYMENT = re.compile(r"\bsub\s*-?\s*total\b|\bpage\s+totals?\b|^\s*totals?\b|\bPAYROLL\s+TOTAL\b|"
                            r"withholding|social\s+secur|state\s+tax|medicare|wage\s+execution|deferred\s+comp|"
                            r"disability\s+ins", re.I)
_MONTHS = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER",
           "NOVEMBER", "DECEMBER")
_DATE = re.compile(r"\b([A-Za-z]{3,10})\.?\s+(\d{1,2}),\s*(\d{4})\b")
_PAYROLL_FIELDS = (("regular_payroll", r"REGULAR\s+PAYROLL\s+TOTAL"), ("overtime_payroll", r"^\s*OVERTIME\s+PAYROLL\s+TOTAL"),
                   ("total_payroll", r"TOTAL\s+PAYROLL"), ("grand_total", r"GRAND\s+TOTAL"))


class PaymentLine(BaseModel):
    page_number: int
    line_no: int                 # line on the page, counted from 1
    po_number: str | None
    vendor: str
    amount: float                # the line total
    by_department: dict[str, float] = Field(default_factory=dict)
    check_note: str = ""         # '' | 'single_amount' | 'columns_unverified'
    raw_line: str


class BillList(BaseModel):
    source_file: str
    list_date: dt.date | None = None       # the date printed at the top of the list
    lines: list[PaymentLine] = Field(default_factory=list)
    stated_total: float | None = None      # last figure on the 'BILL LIST DEPARTMENT TOTALS' line
    regular_payroll: float | None = None
    overtime_payroll: float | None = None
    total_payroll: float | None = None
    grand_total: float | None = None
    ocr: bool = False
    total_note: str = ""                   # '' | 'stated_total_from_departments'

    @property
    def parsed_total(self) -> float:
        return round(sum(p.amount for p in self.lines), 2)

    @property
    def status(self) -> str:
        if self.stated_total is None:
            return "no_stated_total"
        return "reconciled" if abs(self.parsed_total - self.stated_total) < 0.015 else "unreconciled"


def _money(s: str) -> float:
    neg = s.startswith("(") or s.startswith("-")
    v = float(s.strip("()-").replace(",", ""))
    return -v if neg else v


def vendor_key(vendor: str) -> str:
    """'777NUTLEY,LLC' and '777 NUTLEY, LLC' -> '777NUTLEYLLC'."""
    return re.sub(r"[^A-Z0-9]", "", vendor.upper())


def _list_date(text: str) -> dt.date | None:
    for line in text.splitlines()[:12]:
        for m in _DATE.finditer(line):
            mon = difflib.get_close_matches(m.group(1).upper(), _MONTHS, n=1, cutoff=0.75)  # 'JNAUARY' (1-5-16)
            if mon:
                try:
                    return dt.date(int(m.group(3)), _MONTHS.index(mon[0]) + 1, int(m.group(2)))
                except ValueError:
                    continue
    return None


def _columns(header: str) -> list[tuple[int, str]]:
    """(end column, field) of each department label found on the header line."""
    out = []
    for label, fld in _COLUMNS:
        m = re.search(r"\b" + label + r"\b", header, re.I)
        if m:
            out.append((m.end(), fld))
    return out


def _assign(amounts: list[tuple[int, float]], cols: list[tuple[int, str]]) -> tuple[dict[str, float], str]:
    """Department amounts of one line (the last amount is the total). Kept only when they add up to it."""
    total = amounts[-1][1]
    if len(amounts) == 1:
        return {}, "single_amount"
    dept_cols = [(c, f) for c, f in cols if f != "total"]
    if not dept_cols:
        return {}, "columns_unverified"
    by: dict[str, float] = {}
    for end, value in amounts[:-1]:
        fld = min(dept_cols, key=lambda cf: abs(cf[0] - end))[1]
        by[fld] = round(by.get(fld, 0.0) + value, 2)
    if abs(sum(by.values()) - total) > 0.015:
        return {}, "columns_unverified"
    return by, ""


def parse_layout_pages(pages: list[str], source_file: str, ocr: bool = False) -> BillList:
    """Parse layout text, one string per page (pdftotext -layout splits pages with form feeds)."""
    bl = BillList(source_file=source_file, ocr=ocr)
    bl.list_date = _list_date(pages[0]) if pages else None
    cols: list[tuple[int, str]] = []
    stopped = False
    tail: list[str] = []
    for pno, text in enumerate(pages, start=1):
        for lno, line in enumerate(text.splitlines(), start=1):
            line = line.translate(_DASHES)
            if stopped:
                tail.append(line)
                continue
            if _HEADER.search(line):
                cols = _columns(line) or cols
                continue
            if _DEPT_TOTALS.search(line):
                nums = [_money(n) for n in _AMOUNT.findall(line)]
                if len(nums) >= 2 and (abs(nums[-1] - sum(nums[:-1])) <= 0.05 or nums[-1] >= max(nums[:-1])):
                    bl.stated_total = nums[-1]      # the total column (a department figure never exceeds it)
                elif len(nums) >= 2:
                    # the totals column was lost in the scan: the list total is the sum of its departments
                    bl.stated_total, bl.total_note = round(sum(nums), 2), "stated_total_from_departments"
                elif nums:
                    bl.stated_total = nums[0]
                stopped = True
                continue
            if _PAYROLL_START.search(line):
                stopped = True
                tail.append(line)
                continue
            found = [(m.end(), _money(m.group(0)), m.start()) for m in _AMOUNT.finditer(line)]
            if not found:
                continue
            head = line[:found[0][2]]
            if len(re.findall(r"[A-Za-z]", head)) < 2 or _NOT_A_PAYMENT.search(head):
                continue
            head = re.sub(r"^[^A-Za-z0-9]+", "", head)         # OCR specks before the P.O.: '}16-01535', '....17-00046'
            ruled = _RULE_BEFORE_PO.match(head)
            head = head[ruled.end():] if ruled else head
            po = _PO.match(head)
            garbled = None if po else _PO_GARBLED.match(head)
            vendor = re.sub(r"\s+", " ", head[po.end():] if po else head[garbled.end():] if garbled else head).strip(" .:-")
            if ruled or re.search(r"(?:\s+[Il|]){2,}$", vendor):    # 'VERIZON I I': rules, not a name
                vendor = re.sub(r"(?:\s+[Il|])+$", "", re.sub(r"^[Il|]\s?(?=[A-Z])", "", vendor))
            vendor = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9.)&]+$", "", vendor)   # specks around the name: "|LOUISE", "LIBRARY |"
            if not vendor:
                continue
            by, note = _assign([(e, v) for e, v, _ in found], cols)
            bl.lines.append(PaymentLine(page_number=pno, line_no=lno, po_number=po.group(1) if po else None,
                                        vendor=vendor, amount=found[-1][1], by_department=by, check_note=note,
                                        raw_line=re.sub(r"\s+", " ", line).strip()))
    rest = "\n".join(tail)
    for fld, pat in _PAYROLL_FIELDS:
        m = re.search(pat + r"[^\n\d(]*(" + _AMOUNT.pattern + r")", rest, re.I | re.M)
        if m:
            setattr(bl, fld, _money(m.group(1)))
    return bl


def _layout_pages(path: Path) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=120).stdout
    pages = out.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def _ocr_layout_pages(path: Path, dpi: int = 300) -> list[str]:
    """Scanned list (no text layer): OCR that keeps the spacing between words, so columns survive roughly."""
    import pytesseract
    from PIL import Image
    pages = []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(path), f"{tmp}/p"], check=True, timeout=600)
        for img in sorted(Path(tmp).glob("p*.png")):
            pages.append(pytesseract.image_to_string(Image.open(img), config="--psm 6 -c preserve_interword_spaces=1"))
    return pages


def parse_bill_list(path: Path, source_file: str | None = None, try_ocr: bool = True) -> BillList:
    """Text layer first. A list that does not reconcile with its own totals line (most are 2016-2018 scans whose
    embedded OCR splits vendors from amounts) is read again with fresh OCR, and the reading closer to the
    printed total is kept; its status still says whether it reconciles."""
    pages = _layout_pages(path)
    src = source_file or path.name
    text_bl = parse_layout_pages(pages, src) if sum(len(_AMOUNT.findall(p)) for p in pages) >= 5 else None
    if text_bl is not None and (text_bl.status == "reconciled" or not try_ocr):
        return text_bl
    log.info("bill list does not reconcile from its text layer, trying OCR: %s", src)
    try:
        ocr_bl = parse_layout_pages(_ocr_layout_pages(path), src, ocr=True)
    except Exception as e:  # OCR unavailable or failed: keep what the text layer gave
        log.warning("OCR failed for %s: %s", src, e)
        return text_bl or BillList(source_file=src)
    if text_bl is None:
        return ocr_bl

    def gap(b: BillList) -> float:
        stated = b.stated_total if b.stated_total is not None else text_bl.stated_total
        return abs(b.parsed_total - stated) if stated is not None else float("inf")
    return ocr_bl if gap(ocr_bl) < gap(text_bl) else text_bl


PAYMENTS_SCHEMA = """
-- One row per bill list the Board was asked to approve.
CREATE TABLE IF NOT EXISTS bill_lists (
    source_file      TEXT PRIMARY KEY,
    meeting_date     TEXT,      -- meeting whose agenda posted the list
    list_date        TEXT,      -- date printed on the list
    line_count       INTEGER NOT NULL,
    parsed_total     REAL NOT NULL,   -- sum of the payment lines read
    stated_total     REAL,            -- last figure on the list's 'BILL LIST DEPARTMENT TOTALS' line
    status           TEXT NOT NULL,   -- reconciled | unreconciled | no_stated_total
    regular_payroll  REAL, overtime_payroll REAL, total_payroll REAL, grand_total REAL,
    ocr              INTEGER NOT NULL DEFAULT 0,
    total_note       TEXT NOT NULL DEFAULT ''   -- 'stated_total_from_departments': totals column lost in the scan
);
-- One row per payment line (purchase order) on a bill list.
CREATE TABLE IF NOT EXISTS payments (
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    line_no       INTEGER NOT NULL,
    meeting_date  TEXT,
    po_number     TEXT,
    vendor        TEXT NOT NULL,    -- as printed
    vendor_key    TEXT NOT NULL,    -- letters and digits only, upper case: group spellings with this
    amount        REAL NOT NULL,    -- line total
    public_affairs REAL, revenue_finance REAL, public_safety REAL, public_works REAL, parks_property REAL,
    water_sewer_utility REAL,
    check_note    TEXT NOT NULL DEFAULT '',
    raw_line      TEXT NOT NULL,
    PRIMARY KEY (source_file, page_number, line_no)
);
CREATE INDEX IF NOT EXISTS ix_payments_vendor ON payments(vendor_key);
CREATE INDEX IF NOT EXISTS ix_payments_date ON payments(meeting_date);
"""


def store_bill_list(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | str | None,
                    bl: BillList) -> int:
    md = meeting_date.isoformat() if isinstance(meeting_date, dt.date) else meeting_date
    conn.executescript(PAYMENTS_SCHEMA)
    conn.execute("DELETE FROM payments WHERE source_file = ?", (source_file,))
    conn.execute(
        "INSERT OR REPLACE INTO bill_lists (source_file, meeting_date, list_date, line_count, parsed_total, stated_total,"
        " status, regular_payroll, overtime_payroll, total_payroll, grand_total, ocr, total_note)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (source_file, md, bl.list_date.isoformat() if bl.list_date else None, len(bl.lines), bl.parsed_total,
         bl.stated_total, bl.status, bl.regular_payroll, bl.overtime_payroll, bl.total_payroll, bl.grand_total,
         int(bl.ocr), bl.total_note))
    conn.executemany(
        "INSERT INTO payments (source_file, page_number, line_no, meeting_date, po_number, vendor, vendor_key, amount, "
        + ", ".join(DEPARTMENT_FIELDS) + ", check_note, raw_line) VALUES (" + ",".join("?" * (10 + len(DEPARTMENT_FIELDS))) + ")",
        [(source_file, p.page_number, p.line_no, md, p.po_number, p.vendor, vendor_key(p.vendor), p.amount,
          *[p.by_department.get(f) for f in DEPARTMENT_FIELDS], p.check_note, p.raw_line) for p in bl.lines])
    apply_corrections(conn, bill_list=source_file)
    return len(bl.lines)


CORRECTIONS = Path(__file__).resolve().parent / "reference" / "bill_list_corrections.csv"


class ListCorrection(BaseModel):
    """A line of a bill list that the Board took off or corrected at a meeting, with the words that say so."""
    bill_list: str
    po_number: str
    printed: float
    approved: float              # 0 for an item taken off the list
    minutes_file: str
    page_number: int
    words: str
    note: str = ""


def corrections(path: Path = CORRECTIONS) -> list[ListCorrection]:
    with path.open(encoding="utf-8", newline="") as f:
        return [ListCorrection(**row) for row in csv.DictReader(f)]


def apply_corrections(conn: sqlite3.Connection, path: Path = CORRECTIONS, bill_list: str | None = None) -> dict[str, int]:
    """Set each corrected line's amount (of one list, or of all) to what stood after the meeting, and say so in
    ``check_note``. ``raw_line`` keeps what the list prints, and ``bill_lists`` keeps the list's own totals."""
    stats = {"corrected": 0, "line_not_found": 0}
    for c in corrections(path):
        if bill_list not in (None, c.bill_list):
            continue
        kind = "pulled" if c.approved == 0 else "corrected"
        note = f"{kind}: {c.note or 'at the meeting'} ({c.minutes_file} p.{c.page_number}); the list prints {c.printed:,.2f}"
        by = ", ".join(f"{f} = CASE WHEN {f} IS NULL THEN NULL ELSE ? END" for f in DEPARTMENT_FIELDS)
        n = conn.execute(f"UPDATE payments SET amount = ?, check_note = ?, {by} WHERE source_file = ? AND po_number = ? "
                         "AND ABS(amount - ?) < 0.005",
                         (c.approved, note, *[c.approved] * len(DEPARTMENT_FIELDS), c.bill_list, c.po_number, c.printed)).rowcount
        n = n or conn.execute("SELECT COUNT(*) FROM payments WHERE source_file = ? AND po_number = ? AND check_note = ?",
                              (c.bill_list, c.po_number, note)).fetchone()[0]
        stats["corrected" if n else "line_not_found"] += 1
    return stats


def rebuild(conn: sqlite3.Connection, pdf_dir: Path, only: Sequence[str] = ()) -> dict[str, int]:
    """Re-read every ingested bill list (after a parser change), or only the named ones."""
    stats = {"lists": 0, "lines": 0, "reconciled": 0, "unreconciled": 0, "no_stated_total": 0}
    rows = conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'bill_list' "
                        "ORDER BY meeting_date").fetchall()
    if only:
        rows = [r for r in rows if r[0] in set(only)]
    for src, md in rows:
        bl = parse_bill_list(pdf_dir / src, src)
        stats["lines"] += store_bill_list(conn, src, md, bl)
        stats["lists"] += 1
        stats[bl.status] += 1
    conn.commit()
    return stats


if __name__ == "__main__":
    import argparse
    import json
    from boc_config import get_settings
    from boc_db import connect
    ap = argparse.ArgumentParser(description="Rebuild the payments ledger from ingested bill lists")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--file", type=Path, help="parse one bill list and print it")
    ap.add_argument("--corrections", action="store_true", help="apply reference/bill_list_corrections.csv to the stored lines")
    ap.add_argument("--reread", nargs="+", metavar="SOURCE_FILE", help="re-read only these stored bill lists")
    args = ap.parse_args()
    if args.file:
        bl = parse_bill_list(args.file)
        print(json.dumps({"date": str(bl.list_date), "lines": len(bl.lines), "parsed": bl.parsed_total,
                          "stated": bl.stated_total, "status": bl.status}, indent=1))
    elif args.corrections:
        db = connect()
        print(apply_corrections(db))
        db.commit()
    elif args.rebuild or args.reread:
        print(rebuild(connect(), Path(get_settings().pdf_dir), args.reread or ()))
