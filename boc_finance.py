"""Township audits: the auditor's recommendations and the officials-in-office schedule, cited by page.

Every annual audit of the Township (2009 onward, posted on the Township's "Budget and Financial Documents"
page and ingested as ``document_type = 'financial'``) contains

* Part III "Comments and Recommendations", ending with a "Summary of Recommendations" page
  ("It is recommended that: 1. ..." or "NONE"), and a "Corrective Action Plan" paragraph saying what
  became of the prior year's recommendations;
* a supplementary schedule, "Officials in Office and Surety Bonds", naming every commissioner with the
  department each directed and the dates of any change of Mayor or department, and the Township's
  appointed officers (clerk, chief financial officer, attorney, tax collector, ...).

This module copies both, verbatim, into three tables, each row with its source file and page:

    audit_recommendations(audit_year, source_file, page_number, item, text)
    audit_corrective_action(audit_year, source_file, page_number, text)
    audit_officials(audit_year, source_file, page_number, line_no, name, title, bond, member_key)

Nothing is inferred: a recommendation is the auditor's own wording, an official's title is the schedule's
own wording (OCR errors in scanned audits included), and ``member_key`` is only set when the title is Mayor,
Commissioner, or the directorship of one of the five departments a Walsh Act commissioner heads.

    python boc_finance.py              # (re)build the three tables from every ingested audit
    python boc_finance.py --show 2012  # print what was read from one audit
"""
from __future__ import annotations

import argparse
import logging
import re
import sqlite3
import subprocess
from pathlib import Path

from boc_config import get_settings
from boc_db import connect

log = logging.getLogger("boc_finance")

SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_recommendations (
    audit_year INTEGER NOT NULL,    -- the year audited ("2025 Audit" = year ended December 31, 2025)
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    item TEXT NOT NULL,             -- the auditor's number ("1", "2"); '' when the auditor recommended nothing
    text TEXT NOT NULL,             -- verbatim, whitespace collapsed ("NONE" when none)
    PRIMARY KEY (source_file, item)
);
CREATE TABLE IF NOT EXISTS audit_corrective_action (
    audit_year INTEGER NOT NULL,
    source_file TEXT PRIMARY KEY,
    page_number INTEGER NOT NULL,
    text TEXT NOT NULL              -- verbatim "Corrective Action Plan" paragraph on the prior year's recommendations
);
CREATE TABLE IF NOT EXISTS audit_officials (
    audit_year INTEGER NOT NULL,
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    line_no INTEGER NOT NULL,       -- order on the schedule
    name TEXT NOT NULL,             -- verbatim
    title TEXT NOT NULL,            -- verbatim, wrapped lines joined
    bond TEXT NOT NULL DEFAULT '',  -- verbatim bond column ("(A)", "$1,000,000", ...)
    member_key TEXT,                -- commissioner surname key when the title is a commissioner's; else NULL
    PRIMARY KEY (source_file, line_no)
);
CREATE INDEX IF NOT EXISTS ix_audit_officials_member ON audit_officials(member_key, audit_year);
CREATE TABLE IF NOT EXISTS budget_levy (
    budget_year INTEGER NOT NULL,
    stage TEXT NOT NULL,            -- adopted | introduced | certified | amended (from the document's title)
    title TEXT NOT NULL,            -- the title on the Township's finance page
    amount REAL NOT NULL,           -- amount to be raised by taxation for municipal purposes (line 07-190)
    source_file TEXT PRIMARY KEY,
    page_number INTEGER NOT NULL,
    quote TEXT NOT NULL,            -- verbatim (whitespace collapsed) text the amount was read from
    reads INTEGER NOT NULL          -- places in the document where the same amount was read (1 = check the page)
);
CREATE TABLE IF NOT EXISTS tax_levy_split (
    levy_year INTEGER NOT NULL,
    source_file TEXT NOT NULL,      -- the Annual Financial Statement
    page_number INTEGER NOT NULL,
    item TEXT NOT NULL,             -- total_levy | school_tax | county_tax | municipal_and_library
    amount REAL NOT NULL,
    PRIMARY KEY (source_file, item)
);
CREATE TABLE IF NOT EXISTS budget_levy_cap (
    budget_year INTEGER NOT NULL,
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,   -- the budget's levy cap calculation sheet
    item TEXT NOT NULL,             -- two_percent_increase, health_insurance_exclusion, ..., over_under_cap
    amount REAL NOT NULL,           -- as printed; a figure in parentheses is negative
    PRIMARY KEY (source_file, item)
);
"""

_AUDIT_TITLE = re.compile(r"^\s*((?:19|20)\d{2})\s+Audit\s*$", re.I)
# Scanned audits' text layers garble the heading ("SUMMARY OF RECOMMEND A nONS" in 2010).
_SUMMARY = re.compile(r"SUMMARY\s+OF\s+RECOMMEND\s*A\s*(?:TI|T\s+I|Tl|n|ll|11)\s*ONS", re.I)
# What follows the heading on the real page (the table of contents only lists a page number).
_SUMMARY_BODY = re.compile(r"^\W*(?:\(continued\)\W*)?(?:It\s+is\s+recommended|NONE\b|None\b|There\s+(?:are|were)\s+no|"
                           r"No\s+(?:formal\s+)?recommendations|\d{1,2}\s*[.)]\s+\S)", re.I)
_SUMMARY_END = re.compile(r"\*\s*\*\s*\*|\bAPPRECIATION\b|We\s+desire\s+to\s+express|Very\s+truly\s+yours|"
                          r"Respectfully\s+submitted|should\s+any\s+questions\s+arise", re.I)
_ITEM = re.compile(r"(?m)^\s*(\d{1,2}|[lI])\s*[.)]\s+")   # OCR reads "1." as "l." (2015 audit)
_CAP = re.compile(r"Corrective\s+Action\s+Plan\s*\n(.{40,1500}?)(?=\n\s*\n|\n\s*\d{1,3}\s*\n|\n\s*TOWNSHIP OF NUTLEY|"
                  r"\n\s*SUMMARY OF RECOMMENDATIONS|$)", re.I | re.S)
_OFFICIALS = re.compile(r"OFFICIALS\s+IN\s+OFFICE", re.I)
_OFFICIALS_BODY = re.compile(r"following\s+officials\s+were\s+in\s+office", re.I)
_OFFICIALS_END = re.compile(r"^\s*(?:\(A\)|\(B\)|\*|Surety\s+bond|All\s+employees|The\s+(?:above|Township)|Note)", re.I)
_HEADER_ROW = re.compile(r"^\s*Name\s+Title\b|^\s*Amount\s+of\s*$|^\s*Bond\s*$|^\s*Name\s*$", re.I)
# A Walsh Act commissioner is Mayor and/or the director of one of five departments.
_COMMISSIONER_TITLE = re.compile(
    r"\bMayor\b|\bCommissioner\b|Director\s+of\s+(?:the\s+)?(?:Department\s+of\s+)?"
    r"(?:Public\s+Affairs|Revenue\s+(?:and|&)\s+Finance|Public\s+Safety|Public\s+Works|Parks\s+(?:and|&)\s+Public\s+Property)",
    re.I)


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def audits(conn: sqlite3.Connection) -> list[tuple[int, str]]:
    """(audit_year, source_file) for every ingested annual audit."""
    out = []
    for src, title in conn.execute("SELECT source_file, title FROM processed_files WHERE document_type = 'financial'"):
        m = _AUDIT_TITLE.match(title or "")
        if m:
            out.append((int(m.group(1)), src))
    return sorted(out)


def summary_of_recommendations(pages: list[tuple[int, str]], pdf: Path | None = None
                               ) -> tuple[int, list[tuple[str, str]]] | None:
    """(page, [(item, text), ...]) from the audit's Summary of Recommendations, or None if not found.
    With the PDF at hand the page is re-read with its layout kept, so two-column numbering stays in order."""
    for i, (pn, stored) in enumerate(pages):
        text = stored
        if pdf is not None and _SUMMARY.search(stored):
            lay = _layout_page(pdf, pn)
            if _SUMMARY.search(lay):
                text = lay
        for m in _SUMMARY.finditer(text):
            body = text[m.end():]
            if not _SUMMARY_BODY.match(body.lstrip(" \t\r\n:-")):
                continue  # the table of contents, or a running header
            j = i
            while not _SUMMARY_END.search(body) and j + 1 < len(pages) and j - i < 2:
                j += 1
                nxt = (_layout_page(pdf, pages[j][0]) if pdf is not None else "") or pages[j][1]
                body += "\n" + _SUMMARY.sub("", nxt, count=1)
            body = _SUMMARY_END.split(body)[0]
            body = re.sub(r"^\W*(?:\(continued\)\W*)?It\s+is\s+recommended\s+that\s*:?", "", body.strip(), flags=re.I)
            parts = _ITEM.split("\n" + body)
            items: list[tuple[str, str]] = []
            for k in range(1, len(parts) - 1, 2):
                t = _flat(re.sub(r"\n\s*(?:TOWNSHIP OF NUTLEY|\d{1,3})\s*(?=\n)", "\n", parts[k + 1]))
                if t:
                    items.append(("1" if parts[k] in ("l", "I") else parts[k], t))
            if not items:
                lead = _flat(body)[:300]
                if re.match(r"(?:NONE|None|There\s+(?:are|were)\s+no|No\s+(?:formal\s+)?recommendations)", lead):
                    items = [("", lead.split(" * ")[0].strip(" *"))]
            if items:
                return pn, items
    return None


def corrective_action(pages: list[tuple[int, str]]) -> tuple[int, str] | None:
    for pn, text in pages:
        m = _CAP.search(text)
        if m and re.search(r"prior|recommendation|resolved|implement", m.group(1), re.I):
            return pn, _flat(m.group(1))
    return None


def _layout_page(pdf: Path, page: int) -> str:
    """The page as pdftotext lays it out (keeps the Name / Title / Bond columns apart); '' if unavailable."""
    try:
        r = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
                           capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def officials_in_office(pages: list[tuple[int, str]], pdf: Path | None = None
                        ) -> tuple[int, list[tuple[str, str, str]]] | None:
    """(page, [(name, title, bond), ...]) from the Officials in Office schedule, or None."""
    for pn, stored in pages:
        if not _OFFICIALS_BODY.search(stored):  # the heading itself is garbled in some scans (2014)
            continue
        text = stored
        if pdf is not None:
            lay = _layout_page(pdf, pn)
            if _OFFICIALS_BODY.search(lay):
                text = lay
        body = text[_OFFICIALS_BODY.search(text).end():]
        rows: list[list[str]] = []
        for line in body.splitlines()[1:]:
            if not line.strip() or _HEADER_ROW.search(line):
                continue
            if _OFFICIALS_END.search(line):
                break
            indent = len(line) - len(line.lstrip(" "))
            parts = [p.strip() for p in re.split(r"\s{2,}|\t", line.strip()) if p.strip()]
            # Names start at the left margin; an indented single cell continues the previous title. Without
            # layout (OCR text), a single cell that does not look like a name is taken as a continuation too.
            if rows and len(parts) == 1 and (indent >= 8 or not re.match(r"^[A-Z][a-z]+\.?\s+[A-Z]", parts[0])):
                rows[-1][1] = _flat(rows[-1][1] + " " + parts[0])  # a wrapped title
                continue
            if len(parts) == 1:
                continue  # a name with no title on its line cannot be read reliably
            name, title = parts[0], parts[1]
            bond = " ".join(parts[2:])
            rows.append([name, title, bond])
        if rows:
            return pn, [(n, _flat(t), b) for n, t, b in rows]
    return None


def member_key(name: str, title: str) -> str | None:
    if not _COMMISSIONER_TITLE.search(title):
        return None
    words = [w for w in re.findall(r"[A-Za-z'’-]+", name) if len(w) > 1 and not re.fullmatch(r"(?i)jr|sr|ii|iii|esq", w)]
    return words[-1].upper().replace("’", "'") if words else None


# The municipal tax levy: "Amount to be Raised by Taxation for Municipal Purposes", budget line 07-190 (item 6(a),
# sheet 11). Two places print it: the budget's adoption resolution ("(a) $X (item 2 below) for municipal
# purposes") and the sheets themselves. OCR sometimes drops a leading digit, so a figure that is the tail of
# another figure read from the same budget is discarded.
_LEVY_NUM = r"([1-9]\d{0,2}(?:,\d{3}){2,}\.\d{2})"
_LEVY_PATTERNS = (
    re.compile(r"(?is)\(a\)\s*\$\s*" + _LEVY_NUM + r"\s*\(item\s*2\s*below\)\s*for\s+municipal\s+purposes"),
    re.compile(r"(?is)(?:RAISED\s+BY\s+TAXATION\s+FOR\s+MUNICIPAL\s+PURPOSE\w*|Local\s+Tax\s+for\s+Munici\w*\s+Pu\w*)"
               r".{0,60}?07[-\s]?[1l]90\s*\$?\s*" + _LEVY_NUM),
    # the summary page: "(a) Local Tax for Municipal Purposes Including Reserve for Uncollected Taxes (Item 6(a),
    # Sheet 11) 39,184,374.69"; a scan can garble everything but "Reserve for Uncollected Taxes ... Sheet 11"
    re.compile(r"(?is)Reserve\s+for\s+Uncollected\s+Taxes.{0,30}?Sheet\s*[1lI]{1,2}\W{0,4}" + _LEVY_NUM),
)
_BUDGET_TITLE = re.compile(r"^((?:19|20)\d{2})\s+(?:(Adopted|Introduced|Certified)\s+)?Municipal\s+Budget(.*)$", re.I)


def budget_docs(conn: sqlite3.Connection) -> list[tuple[int, str, str, str]]:
    """(year, stage, title, source_file) for each municipal budget document (not presentations or summaries)."""
    out = []
    for title, src in conn.execute("SELECT title, source_file FROM processed_files WHERE document_type = 'financial'"):
        m = _BUDGET_TITLE.match((title or "").strip())
        if not m or re.search(r"(?i)presentation|user friendly|summary", m.group(3)):
            continue
        stage = "amended" if re.search(r"(?i)amend", m.group(3)) else (m.group(2) or "adopted").lower()
        out.append((int(m.group(1)), stage, title, src))
    return sorted(out)


_UFB_TITLE = re.compile(r"^((?:19|20)\d{2})\s+(Adopted|Introduced)\s+User\s+Friendly\s+(?:Municipal\s+)?Budget\s*$", re.I)
# The user-friendly budget's Anticipated Revenue Summary prints the current year's "Local Tax for Municipal
# Purposes" twice on one row: under "Total Anticipated Revenue (Current Year)" and again in the General Budget
# column. Where both budgets are online the figure equals the full budget's line 07-190 (2017, 2021, 2024-2026).
_UFB_LEVY_ROW = re.compile(r"(?i)\bLocal\s+Tax\s+for\s+Municipal\s+Purposes\b([^\n]*)")
_UFB_MONEY = re.compile(r"\$\s?(\d[\d.,\- ]*?[.,]\d\d)(?!\d)")  # a scan may print "$40.1 52-370.40"


def ufb_docs(conn: sqlite3.Connection) -> list[tuple[int, str, str, str]]:
    """(year, stage, title, source_file) for each adopted or introduced user-friendly budget."""
    out = []
    for title, src in conn.execute("SELECT title, source_file FROM processed_files WHERE document_type = 'financial'"):
        m = _UFB_TITLE.match((title or "").strip())
        if m:
            out.append((int(m.group(1)), m.group(2).lower(), title, src))
    return sorted(out)


def levy_from_ufb(pages: list[tuple[int, str]]) -> tuple[float, int, str, int] | None:
    """The current year's municipal tax from a user-friendly budget's revenue summary, accepted only where the
    row's two current-year columns read the same: (amount, page, verbatim row, 2), or None."""
    for pn, text in pages:
        for m in _UFB_LEVY_ROW.finditer(text or ""):
            vals = [int(re.sub(r"\D", "", v)) / 100 for v in _UFB_MONEY.findall(m.group(1))]
            for a, b in zip(vals, vals[1:]):
                if a == b and a >= 100_000:
                    return a, pn, re.sub(r"\s+", " ", m.group(0)).strip(), 2
    return None


def levy_from_pages(pages: list[tuple[int, str]]) -> tuple[float, int, str, int] | None:
    """The budget's tax levy for municipal purposes: (amount, page, verbatim quote, times read), or None."""
    found: list[tuple[str, int, str]] = []
    for pn, text in pages:
        for rx in _LEVY_PATTERNS:
            found += [(m.group(1), pn, re.sub(r"\s+", " ", m.group(0)).strip()) for m in rx.finditer(text or "")]
    if not found:
        return None
    values = {v for v, _, _ in found}
    keep = [f for f in found if not any(o != f[0] and o.endswith(f[0]) for o in values)]
    counts: dict[str, int] = {}
    for v, _, _ in keep:
        counts[v] = counts.get(v, 0) + 1
    best = max(counts, key=lambda v: (counts[v], -min(pn for x, pn, _ in keep if x == v)))
    pn, quote = min((pn, q) for v, pn, q in keep if v == best)
    reads = sum(1 for v, _, _ in found if best.endswith(v))  # a truncated reading of the same figure agrees
    return float(best.replace(",", "")), pn, quote, reads


# The levy cap calculation sheet (N.J.S.A. 40A:4-45.45): two columns side by side, so it is read from the
# layout text, label and figure on the same line.
LEVY_CAP_ITEMS = {
    "two_percent_increase": r"Plus\s+2\s?%\s+CAP\s+Increase",
    "health_insurance_exclusion": r"Allowable\s+Health\s+Insurance\s+Costs?\s+Increase",
    "pension_exclusion": r"Allowable\s+Pension\s+Obligations?\s+Increases?",
    "debt_service_exclusion": r"Allowable\s+Debt\s+Service\s+and\s+Capital\s+Leases\s+Inc\.?",
    "capital_improvements_exclusion": r"Allowable\s+Capital\s+Improvements\s+Increase",
    "total_exclusions": r"Add\s+Total\s+Exclusions",
    "cap_bank_applied": r"Levy\s+CAP\s+Bank\s+Applied",
    "maximum_allowable": r"MAXIMUM\s+ALLOWABLE\s+AMOUNT\s+TO\s+BE\s+RAISED\s+BY\s+TAXATION",
    "over_under_cap": r"OVER\s+OR\s+\(UNDER\)\s+2\s?%\s+LEVY\s+CAP",
}
_CAP_SHEET = re.compile(r"(?i)LEVY\s+CAP\s+CALCULATION|2\s?%\s+LEVY\s+CAP")


def _amount(raw: str) -> float:
    v = float(re.sub(r"[^\d.]", "", raw))
    return -v if raw.strip().startswith("(") else v


def levy_cap_from_layout(pdf: Path) -> tuple[int, dict[str, float]] | None:
    """(page, {item: amount}) from a budget's levy cap calculation sheet, or None."""
    try:
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                              timeout=180).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return levy_cap_from_pages(text.split("\f"))


def levy_cap_from_pages(pages: list[str]) -> tuple[int, dict[str, float]] | None:
    """The fullest levy cap sheet among layout-text pages (1-based page number), or None."""
    best: tuple[int, dict[str, float]] | None = None
    for pn, page in enumerate(pages, 1):
        if not _CAP_SHEET.search(page):
            continue
        got = {}
        for item, label in LEVY_CAP_ITEMS.items():
            m = re.search(label + r"[ \t]+(\(?\$?[ \t]?\d{1,3}(?:,\d{3})*\.\d{2}\)?)", page)
            if m:
                got[item] = _amount(m.group(1))
        if "maximum_allowable" in got and (best is None or len(got) > len(best[1])):
            best = (pn, got)
    return best


def rebuild_levy_cap(conn: sqlite3.Connection) -> int:
    """Read each year's levy cap sheet from the final budget (adopted, else certified, else amended). Needs the
    PDF; where it is absent (the weekly GitHub run) the rows already read are kept."""
    pdf_dir = Path(get_settings().pdf_dir)
    rank = {"adopted": 0, "certified": 1, "amended": 2}
    by_year: dict[int, list[tuple[int, str]]] = {}
    for year, stage, _, src in budget_docs(conn):
        if stage in rank:
            by_year.setdefault(year, []).append((rank[stage], src))
    conn.execute("DELETE FROM budget_levy_cap WHERE source_file NOT IN (SELECT source_file FROM processed_files)")
    n = 0
    for year, docs in sorted(by_year.items()):
        for _, src in sorted(docs):
            pdf = pdf_dir / src
            if not pdf.exists():
                continue
            got = levy_cap_from_layout(pdf)
            if got:
                conn.execute("DELETE FROM budget_levy_cap WHERE budget_year = ?", (year,))
                conn.executemany("INSERT INTO budget_levy_cap VALUES (?,?,?,?,?)",
                                 [(year, src, got[0], k, v) for k, v in got[1].items()])
                n += 1
                break
    return n


# The Annual Financial Statement splits the whole property tax the Township bills: the local school district
# tax, the county taxes and the Township's own amount (municipal purposes plus the minimum library tax). Older
# statements put a form code ("80109-00") between the label and the figure.
_SPLIT_NUM = r"(?:\d{5}-(?:\d{2})?[ \t]+)?\$?[ \t]*(\d{1,3}(?:,\d{3})+\.\d{2})"
TAX_SPLIT_ITEMS = {
    "total_levy": re.compile(r"(?m)[5S]c\.\s+Total\s+((?:19|20)\d{2})\s+Tax\s+Levy[ \t.]+" + _SPLIT_NUM),
    "school_tax": re.compile(r"(?m)^[ \t]*Local\s+District\s+School\s+Tax[ \t]+" + _SPLIT_NUM),
    "county_tax": re.compile(r"(?m)^[ \t]*County\s+Taxes[ \t]+" + _SPLIT_NUM),
    "municipal_and_library": re.compile(r"(?m)Total\s+Amount\s+to\s+be\s+Raised\s+by\s+Taxation[ \t]+" + _SPLIT_NUM),
}
_AFS_TITLE = re.compile(r"^((?:19|20)\d{2})\s+Annual\s+Financial\s+Statement\s*$", re.I)


def tax_split_from_pages(pages: list[str]) -> dict[str, tuple[float, int]]:
    """{item: (amount, page)} from an Annual Financial Statement's layout-text pages."""
    got: dict[str, tuple[float, int]] = {}
    for pn, page in enumerate(pages, 1):
        for item, rx in TAX_SPLIT_ITEMS.items():
            if item in got:
                continue
            m = rx.search(page)
            if m:
                got[item] = (float(m.groups()[-1].replace(",", "")), pn)
    return got


def rebuild_tax_split(conn: sqlite3.Connection) -> int:
    """Read the levy split from each Annual Financial Statement's layout text. Needs the PDF; where it is absent
    the rows already read are kept."""
    pdf_dir = Path(get_settings().pdf_dir)
    conn.execute("DELETE FROM tax_levy_split WHERE source_file NOT IN (SELECT source_file FROM processed_files)")
    n = 0
    for title, src in conn.execute("SELECT title, source_file FROM processed_files WHERE document_type = 'financial'"
                                   ).fetchall():
        m = _AFS_TITLE.match((title or "").strip())
        pdf = pdf_dir / src
        if not m or not pdf.exists():
            continue
        try:
            text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                                  timeout=180).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        got = tax_split_from_pages(text.split("\f"))
        conn.execute("DELETE FROM tax_levy_split WHERE source_file = ?", (src,))
        if len(got) >= 2:  # a scanned statement yields nothing; a partly readable one keeps what was read
            conn.executemany("INSERT INTO tax_levy_split VALUES (?,?,?,?,?)",
                             [(int(m.group(1)), src, pg, k, v) for k, (v, pg) in got.items()])
            n += 1
    return n


def rebuild_levy(conn: sqlite3.Connection) -> int:
    """Read the tax levy from every municipal budget's stored text (no PDF needed)."""
    n = 0
    conn.execute("DELETE FROM budget_levy WHERE source_file NOT IN (SELECT source_file FROM processed_files)")
    for year, stage, title, src in budget_docs(conn):
        pages = [(int(p), t or "") for p, t in conn.execute(
            "SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
        got = levy_from_pages(pages)
        conn.execute("DELETE FROM budget_levy WHERE source_file = ?", (src,))
        if got:
            conn.execute("INSERT INTO budget_levy VALUES (?,?,?,?,?,?,?,?)",
                         (year, stage, title, got[0], src, got[1], got[2], got[3]))
            n += 1
        else:
            log.warning("no tax levy line read from %s", src)
    # A year whose full budget is not online (or unreadable) takes the figure from that stage's user-friendly
    # budget; its row keeps the user-friendly budget's title, so the report and agent say where it came from.
    have = {(y, "adopted" if s != "introduced" else s) for y, s in conn.execute(
        "SELECT budget_year, stage FROM budget_levy WHERE source_file IN (SELECT source_file FROM processed_files "
        "WHERE title NOT LIKE '%User Friendly%')")}
    for year, stage, title, src in ufb_docs(conn):
        conn.execute("DELETE FROM budget_levy WHERE source_file = ?", (src,))
        if (year, stage) in have:
            continue
        pages = [(int(p), t or "") for p, t in conn.execute(
            "SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
        got = levy_from_ufb(pages)
        if got:
            conn.execute("INSERT INTO budget_levy VALUES (?,?,?,?,?,?,?,?)",
                         (year, stage, title, got[0], src, got[1], got[2], got[3]))
            have.add((year, stage))
            n += 1
    return n


def rebuild(conn: sqlite3.Connection, force: bool = False) -> dict[str, int]:
    """Read every ingested audit into the three tables. An audit already read is re-read only when its PDF is
    on disk (its layout is needed to keep the officials' columns apart) or with ``force``; this keeps the
    tables intact where only the database is present (the weekly GitHub run restores no PDFs)."""
    init_schema(conn)
    pdf_dir = Path(get_settings().pdf_dir)
    stats = {"audits": 0, "kept": 0, "recommendations": 0, "audits_without_summary": 0, "corrective_action": 0,
             "officials": 0, "audits_without_officials": 0}
    tables = ("audit_recommendations", "audit_corrective_action", "audit_officials")
    with conn:
        for t in tables:  # rows of audits that are no longer stored (a replaced file)
            conn.execute(f"DELETE FROM {t} WHERE source_file NOT IN (SELECT source_file FROM processed_files)")
        for year, src in audits(conn):
            stats["audits"] += 1
            pdf = pdf_dir / src
            have = conn.execute("SELECT 1 FROM audit_officials WHERE source_file = ? UNION ALL "
                                "SELECT 1 FROM audit_recommendations WHERE source_file = ? LIMIT 1", (src, src)).fetchone()
            if have and not pdf.exists() and not force:
                stats["kept"] += 1
                continue
            for t in tables:
                conn.execute(f"DELETE FROM {t} WHERE source_file = ?", (src,))
            pages = [(int(p), t or "") for p, t in conn.execute(
                "SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
            s = summary_of_recommendations(pages, pdf if pdf.exists() else None)
            if s:
                pn, items = s
                conn.executemany("INSERT OR REPLACE INTO audit_recommendations VALUES (?,?,?,?,?)",
                                 [(year, src, pn, item, text) for item, text in items])
                stats["recommendations"] += sum(1 for item, _ in items if item)
            else:
                stats["audits_without_summary"] += 1
                log.warning("no Summary of Recommendations found in %s", src)
            ca = corrective_action(pages)
            if ca:
                conn.execute("INSERT OR REPLACE INTO audit_corrective_action VALUES (?,?,?,?)", (year, src, ca[0], ca[1]))
                stats["corrective_action"] += 1
            o = officials_in_office(pages, pdf if pdf.exists() else None)
            if o:
                pn, rows = o
                conn.executemany("INSERT OR REPLACE INTO audit_officials VALUES (?,?,?,?,?,?,?,?)",
                                 [(year, src, pn, i, n, t, b, member_key(n, t)) for i, (n, t, b) in enumerate(rows, 1)])
                stats["officials"] += len(rows)
            else:
                stats["audits_without_officials"] += 1
                log.warning("no Officials in Office schedule found in %s", src)
        stats["budget_levies"] = rebuild_levy(conn)
        stats["levy_cap_sheets"] = rebuild_levy_cap(conn)
        stats["tax_split_statements"] = rebuild_tax_split(conn)
    return stats


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="Read audit recommendations and officials-in-office schedules")
    ap.add_argument("--show", type=int, metavar="YEAR", help="print what was read from one audit year")
    ap.add_argument("--force", action="store_true", help="re-read audits even when their PDF is not on disk")
    args = ap.parse_args()
    conn = connect()
    print(rebuild(conn, force=args.force))
    if args.show:
        for r in conn.execute("SELECT item, page_number, text FROM audit_recommendations WHERE audit_year = ? "
                              "ORDER BY CAST(item AS INTEGER)", (args.show,)):
            print(f"REC {r[0] or '-'} (p.{r[1]}): {r[2]}")
        for r in conn.execute("SELECT page_number, text FROM audit_corrective_action WHERE audit_year = ?", (args.show,)):
            print(f"CORRECTIVE ACTION (p.{r[0]}): {r[1]}")
        for r in conn.execute("SELECT line_no, page_number, name, title, bond, member_key FROM audit_officials "
                              "WHERE audit_year = ? ORDER BY line_no", (args.show,)):
            print(f"OFFICIAL {r[0]:>2} (p.{r[1]}): {r[2]} | {r[3]} | {r[4]} | {r[5] or ''}")


if __name__ == "__main__":
    main()
