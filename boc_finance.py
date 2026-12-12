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
