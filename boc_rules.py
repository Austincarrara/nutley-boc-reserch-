"""The State's rules for municipalities (New Jersey Administrative Code, Title 5).

Statutes say what a town must do; many of the details are in rules adopted by the Local Finance Board and the
Division of Local Government Services: how far a change order may raise a contract (N.J.A.C. 5:30-11), when the
finance officer must certify that money is available (5:30-5), what an annual audit covers (5:30-6), how contracts are
bid (5:34), how an ethics complaint is handled (5:35), how a public meeting may be held remotely (5:39).

The Division posts each subchapter as a PDF, listed at https://www.nj.gov/dca/dlgs/resources/rules_reg.shtml .
Every section becomes one ``law_sections`` row (corpus ``NJAC``) and a one-page document whose ``source_file`` is its
citation (``N.J.A.C. 5:30-11.3``), exactly like the statutes in ``boc_statutes``, so a quote from a rule is checked
against the official text in the same way. ``version`` says how current the Division's copy is.

The Local Finance Board applies the Local Government Ethics Law to local officers "who are not otherwise regulated by a
county or municipal code of ethics" (N.J.S.A. 40A:9-22.4). It has published 52 of its advisory opinions (1991-2016): may
an official's own firm bid, may a member vote on the police contract when a son is an officer. They are stored the same
way (corpus ``LFB``). The file is a scan: the question and the answer come from the Board's own tables, copied by eye
into ``reference/ethics_opinions.csv``; the letters are read by OCR. The Board removed the names, so none can be tied to
a town.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import logging
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
import requests

from boc_db import connect
from boc_pdf import extract_pages
from boc_statutes import STATUTE_SCHEMA, LawUnit, law_dir, mark_relevance, store_units

log = logging.getLogger("boc_rules")

RULES_PAGE = "https://www.nj.gov/dca/dlgs/resources/rules_reg.shtml"
RULES_BASE = "https://www.nj.gov/dca/dlgs/resources/rules_docs/"

# Title 5 subchapters the Division files for local government, including those that sit beside municipal work
# (authorities, new-home disclosures, deferred compensation).
RULE_FILES: tuple[str, ...] = (
    *(f"5_30/530_{n}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, "9a", 10, 11, 12, 13, 14, 15, 16, 17, 18)),
    *(f"5_31/531_{n}" for n in range(1, 10)),
    *(f"5_32/532_{n}" for n in range(1, 6)),
    *(f"5_33/533_{n}" for n in (1, 3, 4)),
    *(f"5_34/534_{n}" for n in range(1, 11)),
    "5_35/535_1", "5_35/535_2",
    "5_36/536_3", "5_36/536_4",
    *(f"5_37/537_{n}" for n in range(1, 13)),
    "5_38/538_1", "5_39/539_1",
)
BUNDLE = "NJAC"

OPINIONS_URL = ("https://www.nj.gov/dca/divisions/dlgs/programs/ethics_docs/"
                "all%20public%20advisory%20opinions.pdf")
OPINIONS_SHA256 = "db5a6a498eba5c517b0b040efbb36f82f01d4695b64312ee562d7a8817cdc7cb"   # the file the page numbers below were read from
OPINIONS_CSV = Path(__file__).resolve().parent / "reference" / "ethics_opinions.csv"
OPINIONS_BUNDLE = "LFB_OPINIONS"
RECHECK_DAYS = 7                       # the weekly sync looks again after this long

_ID = r"5:\d{2}-\d+[A-Z]?\.\d+[A-Z]?"
_SECTION_ID = re.compile(rf"^N\.J\.A\.C\. ({_ID})$")
_HEADING = re.compile(rf"^§ ({_ID})\.? (.*)$")
_PLAIN_HEADING = re.compile(rf"^({_ID})\.? (.*)$")
_VERSION = re.compile(r"published through the New Jersey Register, (Vol\. \d+ No\. \d+, \w+ \d+,? \d{4})")
_CHAPTER_NAME = re.compile(r"TITLE 5\. (.+?) >")
_FURNITURE = re.compile(r"^(?:NEW JERSEY ADMINISTRATIVE CODE|Copyright © \d{4} by the New Jersey Office of Administrative Law|"
                        r"End of Document)$")
# '(a) ...', '1. ...', 'ii. ...' and a definition ('"Change order" means ...') each begin a paragraph.
_ENUMERATOR = re.compile(r"^(?:\([a-z0-9]{1,4}\)|\d{1,3}\.|[ivxl]{1,6}\.|[A-Z]\.|\(\d+\))\s|^[\"“]")


@dataclass(frozen=True)
class RuleLine:
    page: int
    top: float
    size: float
    bold: bool
    text: str


def rule_lines(path: Path) -> list[RuleLine]:
    """The printed lines of one file with their type size, which is what tells a heading from the rule's text."""
    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for line in page.extract_text_lines(return_chars=True):
                first = line["chars"][0]
                out.append(RuleLine(page.page_number, float(line["top"]), float(first["size"]),
                                    "Bold" in first["fontname"], re.sub(r"\s+", " ", line["text"]).strip()))
    return out


def _without_running_heads(lines: list[RuleLine]) -> list[RuleLine]:
    """Drop 'Page 2 of 2' and the section heading repeated under it at the top of each following page."""
    out: list[RuleLine] = []
    heading = ""
    skipping = ""                      # what is left of the running head still to be printed on this page
    for ln in lines:
        if ln.size >= 13:
            m = _HEADING.match(ln.text)
            if m:
                heading = ln.text
            elif heading and out and out[-1].size >= 13 and not _SECTION_ID.match(ln.text) and ln.text != "History":
                heading += " " + ln.text
        if re.fullmatch(r"Page \d+ of \d+", ln.text) and ln.top < 40:
            skipping = heading
            continue
        if skipping:
            if skipping.startswith(ln.text):
                skipping = skipping[len(ln.text):].strip()
                continue
            skipping = ""
        if _FURNITURE.match(ln.text):
            continue
        out.append(ln)
    return out


def _joined(lines: list[RuleLine]) -> str:
    """The lines as printed, with a blank line before each numbered paragraph or definition."""
    out: list[str] = []
    for ln in lines:
        numbered = _ENUMERATOR.match(ln.text) and (ln.bold or ln.text[0] in "\"“(")
        if out and (ln.size >= 13 or ln.text == "HISTORY:" or numbered):
            out.append("")
        out.append(ln.text)
    return "\n".join(out)


def parse_rules(lines: list[RuleLine], fallback_version: str = "") -> list[LawUnit]:
    """The sections of one posted file."""
    lines = _without_running_heads(lines)
    if not any(_SECTION_ID.match(ln.text) for ln in lines):
        return _parse_plain(lines, fallback_version)
    units: list[LawUnit] = []
    starts = [i for i, ln in enumerate(lines) if ln.size >= 13 and _SECTION_ID.match(ln.text)] + [len(lines)]
    for a, b in zip(starts, starts[1:]):
        ident = _SECTION_ID.match(lines[a].text).group(1)  # type: ignore[union-attr]
        block = lines[a + 1:b]
        at = next((i for i, ln in enumerate(block) if ln.size >= 13 and _HEADING.match(ln.text)), None)
        if at is None:
            log.warning("N.J.A.C. %s: no heading found", ident)
            continue
        preface = " ".join(ln.text for ln in block[:at])
        end = at + 1
        while end < len(block) and block[end].size >= 13 and block[end].text != "History":
            end += 1
        heading = " ".join(ln.text for ln in block[at:end])
        version = _VERSION.search(preface)
        name = _CHAPTER_NAME.search(preface)
        body = block[end:]
        hist_at = next((i for i, ln in enumerate(body) if ln.size >= 13 and ln.text == "History"), len(body))
        units.append(_unit(ident, _HEADING.sub(r"\2", heading), heading + "\n\n" + _joined(body),
                           " ".join(ln.text for ln in body[hist_at + 1:]),
                           f"New Jersey Register {version.group(1)}" if version else fallback_version,
                           name.group(1) if name else "COMMUNITY AFFAIRS"))
    return units


def _parse_plain(lines: list[RuleLine], version: str) -> list[LawUnit]:
    """A file typed without the code publisher's headings (5:39-1): bold lines beginning with the section's number."""
    units: list[LawUnit] = []
    starts = [i for i, ln in enumerate(lines) if ln.bold and _PLAIN_HEADING.match(ln.text)] + [len(lines)]
    for a, b in zip(starts, starts[1:]):
        end = a + 1
        while end < b and lines[end].bold:
            end += 1
        heading = " ".join(ln.text for ln in lines[a:end])
        m = _PLAIN_HEADING.match(heading)
        body = [ln for ln in lines[end:b] if not re.fullmatch(r"\d{1,3}", ln.text)]   # printed page numbers
        units.append(_unit(m.group(1), m.group(2), heading + "\n\n" + _joined(body), "", version))  # type: ignore[union-attr]
    return units


def _unit(ident: str, heading: str, text: str, history: str, version: str, title: str = "COMMUNITY AFFAIRS") -> LawUnit:
    return LawUnit(citation=f"N.J.A.C. {ident}", corpus="NJAC", title_no="5", title_name=title,
                   chapter=ident.split("-")[0], section=ident, heading=heading.strip(), text=text.strip(),
                   history_note=re.sub(r"^HISTORY:\s*", "", history).strip(), version=version)


def rules_dir() -> Path:
    d = law_dir() / "njac"
    d.mkdir(parents=True, exist_ok=True)
    return d


def download_rules(dest: Path | None = None, session: requests.Session | None = None, pause: float = 0.3) -> list[str]:
    """Fetch every file of ``RULE_FILES``; the names of any that could not be fetched (their old copy is kept)."""
    dest = dest or rules_dir()
    s = session or requests.Session()
    s.headers.setdefault("User-Agent", "nutley-boc-research/1.0 (public records research)")
    failed = []
    for name in RULE_FILES:
        out = dest / (name.rsplit("/", 1)[-1] + ".pdf")
        try:
            r = s.get(f"{RULES_BASE}{name}.pdf", timeout=60)
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                raise ValueError("not a PDF")
            tmp = out.with_suffix(".part")
            tmp.write_bytes(r.content)
            tmp.replace(out)
        except (requests.RequestException, ValueError) as e:
            log.warning("%s: %s", name, e)
            failed.append(name)
        time.sleep(pause)
    return failed


def _file_date(path: Path) -> str:
    with pdfplumber.open(path) as pdf:
        m = re.match(r"D:(\d{4})(\d{2})(\d{2})", str((pdf.metadata or {}).get("ModDate") or ""))
    return "-".join(m.groups()) if m else ""


def ingest_rules(conn: sqlite3.Connection | None = None, download: bool = True, force: bool = False,
                 src: Path | None = None) -> dict[str, object]:
    """Bring the rules up to date. Nothing is rewritten unless a file's bytes changed."""
    conn = conn or connect()
    conn.executescript(STATUTE_SCHEMA)
    src = src or rules_dir()
    now = dt.datetime.now(dt.timezone.utc)
    prev = conn.execute("SELECT sha256, fetched_at FROM law_sources WHERE bundle = ?", (BUNDLE,)).fetchone()
    if prev and not force and now - dt.datetime.fromisoformat(prev[1]) < dt.timedelta(days=RECHECK_DAYS):
        return {"status": "checked recently"}
    failed = download_rules(src) if download else []
    paths = [src / (n.rsplit("/", 1)[-1] + ".pdf") for n in RULE_FILES]
    missing = [p.name for p in paths if not p.exists()]
    if missing:                        # a section absent from a partial set must not be logged as repealed
        return {"status": "incomplete", "missing": missing}
    digest = hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in paths)).hexdigest()
    if prev and prev[0] == digest and not force:
        conn.execute("UPDATE law_sources SET fetched_at = ? WHERE bundle = ?", (now.isoformat(timespec="seconds"), BUNDLE))
        conn.commit()
        return {"status": "unchanged", "not_fetched": failed}
    units = [u for p in paths for u in parse_rules(rule_lines(p), f"as posted by the Division, file dated {_file_date(p)}")]
    versions = sorted({u.version for u in units})
    stats: dict[str, object] = dict(store_units(conn, "NJAC", versions[0], units))
    conn.execute("INSERT OR REPLACE INTO law_sources VALUES (?,?,?,?,?,?)",
                 (BUNDLE, RULES_PAGE, digest, "; ".join(versions), len(units), now.isoformat(timespec="seconds")))
    conn.commit()
    stats["sections"] = len(units)
    stats["not_fetched"] = failed
    return stats


def read_opinions(path: Path = OPINIONS_CSV) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def opinion_units(pages: dict[int, str], rows: list[dict[str, str]], file_date: str) -> list[LawUnit]:
    """One unit per advisory opinion: the Board's own summary of question and answer, then the letter as scanned."""
    units = []
    for r in rows:
        first, last = int(r["first_page"]), int(r["last_page"])
        letter = "\n\n".join(pages.get(n, "").strip() for n in range(first, last + 1))
        where = f"page {first}" if first == last else f"pages {first}-{last}"
        units.append(LawUnit(
            citation=f"Local Finance Board Advisory Opinion {r['number']}", corpus="LFB", title_no="40A",
            title_name=r["topic"], chapter="40A:9", section=r["number"], heading=r["question"],
            text=f"{r['topic']}\n\nFile Number {r['number']}\n\nQuestion Presented: {r['question']}\n\n"
                 f"Board's Opinion: {r['opinion']}\n\n40A:9-22.5 Reference: {r['clauses']}\n\n{letter}",
            history_note=f"{r['opinion'].rstrip('.')}. 40A:9-22.5 Reference: {r['clauses']}",
            version=f"Local Finance Board, Public Advisory Opinions, file dated {file_date}: the table on page "
                    f"{r['table_page']}, the letter on {where} (letter read by OCR)"))
    return units


def ingest_opinions(conn: sqlite3.Connection | None = None, download: bool = True, force: bool = False,
                    path: Path | None = None) -> dict[str, object]:
    """Store the published ethics opinions once. The page numbers in the reference file belong to one edition of the
    PDF, so a changed file is reported and left for someone to read."""
    conn = conn or connect()
    conn.executescript(STATUTE_SCHEMA)
    path = path or law_dir() / "lfb_ethics_advisory_opinions.pdf"
    now = dt.datetime.now(dt.timezone.utc)
    prev = conn.execute("SELECT sha256, fetched_at FROM law_sources WHERE bundle = ?", (OPINIONS_BUNDLE,)).fetchone()
    if prev and not force and now - dt.datetime.fromisoformat(prev[1]) < dt.timedelta(days=RECHECK_DAYS):
        return {"status": "checked recently"}
    if download:
        r = requests.get(OPINIONS_URL, timeout=120, headers={"User-Agent": "nutley-boc-research/1.0 (public records research)"})
        r.raise_for_status()
        path.write_bytes(r.content)
    if not path.exists():
        return {"status": "missing"}
    if hashlib.sha256(path.read_bytes()).hexdigest() != OPINIONS_SHA256:
        return {"status": "the file changed: check reference/ethics_opinions.csv against it"}
    if prev and not force:
        conn.execute("UPDATE law_sources SET fetched_at = ? WHERE bundle = ?",
                     (now.isoformat(timespec="seconds"), OPINIONS_BUNDLE))
        conn.commit()
        return {"status": "unchanged"}
    pages = {p.page_number: p.text for p in extract_pages(path)}
    units = opinion_units(pages, read_opinions(), _file_date(path))
    stats: dict[str, object] = dict(store_units(conn, "LFB", "Local Finance Board, Public Advisory Opinions", units))
    conn.execute("INSERT OR REPLACE INTO law_sources VALUES (?,?,?,?,?,?)",
                 (OPINIONS_BUNDLE, OPINIONS_URL, OPINIONS_SHA256, f"file dated {_file_date(path)}", len(units),
                  now.isoformat(timespec="seconds")))
    conn.commit()
    return stats


def sync(conn: sqlite3.Connection, download: bool = True, force: bool = False) -> dict[str, object]:
    """Rules and opinions together; what is searched first (``mark_relevance``) is redone when either changed."""
    report: dict[str, object] = {"rules": ingest_rules(conn, download=download, force=force),
                                 "ethics_opinions": ingest_opinions(conn, download=download, force=force)}
    if any(isinstance(v, dict) and (v.get("added") or v.get("amended") or v.get("removed")) for v in report.values()):
        report["relevance"] = mark_relevance(conn)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-download", action="store_true", help="use the PDFs already in data/law/raw")
    ap.add_argument("--force", action="store_true", help="read the files again even if they are unchanged")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(json.dumps(sync(connect(), download=not args.no_download, force=args.force), indent=1, default=str))


if __name__ == "__main__":
    main()
