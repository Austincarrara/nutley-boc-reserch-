"""The Township website's own pages about the Board, and the files on its Public Notices pages.

Two kinds of record, both from www.nutleynj.org:

* ``township_page``: a page of the site, stored as text (one page; source_file
  ``undated_township_page_<slug>.html``). They are the Board of Commissioners' roster since 1912, the
  Township's mayors since 1912, each commissioner's biography, the commission form of government, and the
  boards' own pages. They are the Township's own statements: a biography is what the Township publishes
  about its official, not a record of a Board action. A page whose text matches one already stored (the
  site serves some biographies at two addresses) is recorded as a duplicate and not stored twice.
* ``public_notice``: a file linked from the Public Notices pages (2016 to date) or the Roche redevelopment
  page. These are notices of contract awards and change orders, bid notices, Sunshine notices of special
  meetings, annual meeting schedules, notices of adopted ordinances, affidavits of publication and
  election results. Each is fetched once and de-duplicated by SHA-256 against every stored file; blank
  forms are not fetched. They are undated here: each notice's dates are in its own text.

The roster and mayors tables are also copied into ``township_roster``, one row per person (per period for
a mayor), with the years exactly as printed. ``member_key`` is set only for the Board's members since
2008, matched by full name and never by surname alone. The roster also lists earlier commissioners who
share those surnames, and the record says nothing about whether they are related.

usage: python boc_site.py                 # read the pages, fetch new notice files, ingest them
       python boc_site.py --pages-only    # only the pages and the roster (no files)
       python boc_site.py --discover-only # list new notice files without fetching them
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup

from boc_db import connect
from boc_law import LAW_SCHEMA, extract_citations, store_citations
from boc_models import DocumentMeta, DocumentType, ExtractedDocument, PageText
from boc_rag import build_chunks, index_chunks
from boc_scrape import BASE, REQUEST_DELAY_S, _fix_url, _get, _session, init_scrape_schema

log = logging.getLogger("boc_site")

# the site's pages about the Board, its members, its form of government and the boards it appoints
SITE_PAGES: dict[str, str] = {
    "/board-of-commissioners": "Board of Commissioners",
    "/board-of-commissioners-1912-to-present": "Board of Commissioners - 1912 to Present",
    "/township-of-nutley-mayors": "Township of Nutley Mayors - 1912 to Present",
    "/commission-form-of-government": "Commission Form of Government",
    "/Mayor-John-V-Kelly-III": "Mayor John V. Kelly, III - Biography",
    "/Commissioner-John-V-Kelly-III": "Commissioner John V. Kelly, III - Biography",
    "/commissioner-thomas-j-evans": "Commissioner Thomas J. Evans - Biography",
    "/commissioner-alphonse-petracco": "Commissioner Alphonse Petracco - Biography",
    "/commissioner-dr-joseph-p-scarpelli": "Commissioner Dr. Joseph P. Scarpelli - Biography",
    "/mayor-dr-joseph-p-scarpelli": "Mayor Dr. Joseph P. Scarpelli - Biography",
    "/commissioner-mauro-g-tucci": "Commissioner Mauro G. Tucci - Biography",
    "/planning-board": "Planning Board",
    "/zoning-board-of-adjustment": "Zoning Board of Adjustment",
    "/historic-preservation-committee": "Historic Preservation Committee",
    "/rent-leveling-board": "Rent Leveling Board",
    "/library-board-of-trustees": "Library Board of Trustees",
    "/shade-tree-committee": "Shade Tree Committee",
    "/roche": "Roche Redevelopment",
    "/purchasing-department": "Purchasing Department",
}
ROSTER_PAGES = {"/board-of-commissioners-1912-to-present": "commissioners", "/township-of-nutley-mayors": "mayors"}
# pages whose files are fetched (as public_notice)
NOTICE_PAGES: dict[str, str] = {
    "/publicnotices": "Public Notices",
    **{f"/{y}-public-notices": f"{y} Public Notices" for y in range(2016, 2021)},
    **{f"/{y}PublicNotices": f"{y} Public Notices" for y in range(2021, dt.date.today().year + 1)},
    "/roche": "Roche Redevelopment",
}
_NOTICE_YEAR_HREF = re.compile(r"(?i)(?:https?://(?:www\.)?nutleynj\.org)?/((?:20\d{2})(?:-public-notices|PublicNotices))/??$")
SOURCE = "site_notices"
# blank forms and other sites' files are not records
_SKIP_LINK = re.compile(r"(?i)/Forms-Permits-Applications/(?!Roche/)|irs\.gov|/OPRA%20Request|Printable%20Flyer")
_DOC_LINK = re.compile(r"(?i)\.(?:pdf|docx?|xlsx?)(?:$|[?#])")
_GENERIC_TEXT = re.compile(r"(?i)^(?:download|affidavit|click here|here|printable flyer|change order\s*#?\s*\d*|"
                           r"view|link|pdf)?$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS township_pages (
    url           TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    source_file   TEXT,             -- the stored document (NULL for a duplicate)
    sha256        TEXT,
    duplicate_of  TEXT,             -- the url of the stored page with the same text
    links         TEXT,             -- the documents the page links to, one per line
    retrieved_on  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS township_roster (
    list          TEXT NOT NULL,    -- 'commissioners' (1912 to present) or 'mayors' (1912 to present)
    position      INTEGER NOT NULL, -- order on the page (row by row, left to right)
    name          TEXT NOT NULL,    -- as printed
    years         TEXT NOT NULL,    -- as printed ('' when the page prints none)
    first_year    INTEGER,          -- the earliest year printed in `years`
    last_year     INTEGER,          -- the latest year printed, NULL when the period is open ('2000-')
    open_ended    INTEGER NOT NULL, -- 1 when the printed period runs to date ('2000-', '2024 -')
    member_key    TEXT,             -- only for the Board's members since 2008, by full name
    source_file   TEXT NOT NULL,
    PRIMARY KEY (list, position, years)
);
"""

# The Board's members since 2008 by the full names the Township prints. Others on the roster who share a
# surname (Carl A. Orechio, Frank A. Cocchiola, John V. Kelly, George A. Rogers) are different people.
FULL_NAMES: dict[str, str] = {
    "carmen a. orechio": "ORECHIO", "peter c. scarpelli": "SCARPELLI", "joanne cocchiola": "COCCHIOLA",
    "mauro g. tucci": "TUCCI", "thomas j. evans": "EVANS", "joseph p. scarpelli": "SCARPELLI",
    "dr. joseph p. scarpelli": "SCARPELLI", "alphonse petracco": "PETRACCO", "steven l. rogers": "ROGERS",
    "john v. kelly, iii": "KELLY", "john v. kelly iii": "KELLY",
}


def member_of(name: str) -> str | None:
    return FULL_NAMES.get(re.sub(r"\s+", " ", name).strip().lower())


def _clean(s: str) -> str:
    return re.sub(r"[ \t]+", " ", s.replace("\xa0", " ")).strip()


def _content(soup: BeautifulSoup):
    return soup.find(id="evo_interior_content_body") or soup.find(id="evo_interior_content") or soup.body or soup


def _table_lines(table) -> list[str]:
    """A table as lines of ' | '-joined cells. A table whose header repeats ('Name | Years Served | Name |
    Years Served') is read as side-by-side lists: one line per entry, row by row."""
    rows = [[_clean(c.get_text("; ", strip=True)) for c in tr.find_all(["td", "th"])] for tr in table.find_all("tr")]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    head, width = rows[0], len(rows[0])
    step = next((k for k in range(1, width) if width % k == 0 and head == head[:k] * (width // k)), width)
    out = [" | ".join(c for c in head[:step] if c)]
    for r in rows[1:]:
        for i in range(0, len(r), step):
            cells = [c for c in r[i:i + step] if c]
            if cells:
                out.append(" | ".join(cells))
    return out


def page_text(page_html: str) -> tuple[str, list[str]]:
    """The page's own content as text (tables one line per row or entry) and the documents it links to."""
    soup = BeautifulSoup(page_html, "html.parser")
    body = _content(soup)
    for s in body(["script", "style", "nav", "header", "footer", "form"]):
        s.decompose()
    links = sorted({_fix_url(a["href"]) for a in body.find_all("a", href=True) if _DOC_LINK.search(a["href"])})
    for t in body.find_all("table"):
        t.replace_with(soup.new_string("\n" + "\n".join(_table_lines(t)) + "\n"))
    # a line per block (paragraph, heading, list item); inline markup ('<strong>Mauro G. Tucci</strong> is ...')
    # stays inside its sentence so a quote of it matches the stored text
    for br in body.find_all("br"):
        br.replace_with("\n")
    for tag in body.find_all(["p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "section"]):
        tag.insert_before("\n")
        tag.insert_after("\n")
    text = "\n".join(ln for ln in (_clean(x) for x in body.get_text("").split("\n")) if ln)
    return text, links


def _years(printed: str) -> tuple[int | None, int | None, int]:
    ys = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", printed)]
    if not ys:
        return None, None, 0
    open_ended = int(bool(re.search(r"(?:19|20)\d{2}\s*-\s*$", printed)))
    return min(ys), (None if open_ended else max(ys)), open_ended


def roster_rows(page_html: str, list_name: str, source_file: str) -> list[tuple]:
    """The roster's or the mayors' table, one row per person (per printed period for a mayor)."""
    soup = BeautifulSoup(page_html, "html.parser")
    out: list[tuple] = []
    pos = 0
    for table in _content(soup).find_all("table"):
        lines = _table_lines(table)
        for ln in lines[1:]:
            name, _, years = ln.partition(" | ")
            pos += 1
            periods = [p.strip() for p in years.split(";") if p.strip()] if list_name == "mayors" else [years.strip()]
            for p in periods or [""]:
                first, last, open_ended = _years(p)
                out.append((list_name, pos, name.strip(), p, first, last, open_ended, member_of(name), source_file))
    return out


def notice_links(page_html: str, page_title: str) -> list[tuple[str, str]]:
    """(url, title) for each document a notices page links to, once per URL; blank forms skipped."""
    soup = BeautifulSoup(page_html, "html.parser")
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for a in _content(soup).find_all("a", href=True):
        href = a["href"]
        if not _DOC_LINK.search(href) and "/media/" not in href and "/meetingfiles/" not in href:
            continue
        url = _fix_url(href)
        if url in seen or _SKIP_LINK.search(url):
            continue
        seen.add(url)
        text = _clean(a.get_text(" ", strip=True))
        fname = re.sub(r"(?i)\.(pdf|docx?|xlsx?)$", "", Path(unquote(urlparse(url).path)).name)
        label = text if text and not _GENERIC_TEXT.match(text) else ""
        title = f"{page_title}: " + (f"{label} ({fname})" if label and label.lower() != fname.lower()
                                     else label or fname)
        out.append((url, title[:240]))
    return out


def store_page(conn: sqlite3.Connection, url: str, title: str, body: str, links: list[str]) -> str:
    """Store one page (its text under its label); 'added', 'updated', 'unchanged' or 'duplicate'. The SHA-256
    is of the page's own text, so one page served at two addresses is stored once."""
    conn.executescript(SCHEMA)
    conn.executescript(LAW_SCHEMA)
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    text = f"{title}\n{body}"
    slug = re.sub(r"[^A-Za-z0-9-]+", "_", urlparse(url).path.strip("/")) or "home"
    src = f"undated_township_page_{slug}.html"
    now = dt.datetime.now().isoformat(timespec="seconds")
    prev = conn.execute("SELECT sha256, source_file FROM township_pages WHERE url = ?", (url,)).fetchone()
    if prev and prev[0] == sha and prev[1]:
        return "unchanged"
    other = conn.execute("SELECT source_file FROM processed_files WHERE sha256 = ?", (sha,)).fetchone()
    if other and other[0] != src:
        dup = conn.execute("SELECT url FROM township_pages WHERE source_file = ?", (other[0],)).fetchone()
        conn.execute("INSERT OR REPLACE INTO township_pages VALUES (?,?,?,?,?,?,?)",
                     (url, title, None, sha, dup[0] if dup else other[0], "\n".join(links), now))
        return "duplicate"
    for s in {src, prev[1] if prev else None} - {None}:
        conn.execute("DELETE FROM processed_files WHERE source_file = ?", (s,))
        conn.execute("DELETE FROM pages WHERE source_file = ?", (s,))
        conn.execute("DELETE FROM law_citations WHERE source_file = ?", (s,))
        if s != src:
            index_chunks(conn, s, [])
    conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, "
                 "page_count, ocr_pages, doc_format) VALUES (?,?,?,?,?,?,?,?,?)",
                 (sha, src, url, None, DocumentType.TOWNSHIP_PAGE.value, title, 1, 0, "text"))
    pages = [PageText(page_number=1, text=text, ocr=False)]
    conn.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,?)", (src, 1, text, 0))
    store_citations(conn, src, None, extract_citations(pages), {})
    meta = DocumentMeta(source_file=src, meeting_date=None, document_type=DocumentType.TOWNSHIP_PAGE, title=title)
    index_chunks(conn, src, build_chunks(ExtractedDocument(meta=meta, sha256=sha, pages=pages)))
    conn.execute("INSERT OR REPLACE INTO township_pages VALUES (?,?,?,?,?,?,?)",
                 (url, title, src, sha, None, "\n".join(links), now))
    return "updated" if prev else "added"


def rebuild_roster(conn: sqlite3.Connection) -> int:
    """Re-read the roster and mayors tables from the stored pages' html (kept in township_page_html)."""
    conn.executescript(SCHEMA)
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'township_page_html'").fetchone():
        return 0
    conn.execute("DELETE FROM township_roster")
    n = 0
    for path, list_name in ROSTER_PAGES.items():
        row = conn.execute("SELECT p.source_file, h.html FROM township_pages p JOIN township_page_html h "
                           "ON h.url = p.url WHERE p.url = ? AND p.source_file IS NOT NULL",
                           (_fix_url(BASE + path),)).fetchone()
        if not row:
            continue
        rows = roster_rows(row[1], list_name, row[0])
        conn.executemany("INSERT OR REPLACE INTO township_roster VALUES (?,?,?,?,?,?,?,?,?)", rows)
        n += len(rows)
    return n


def read_pages(conn: sqlite3.Connection, sess=None) -> dict[str, int]:
    conn.executescript(SCHEMA)
    conn.executescript(LAW_SCHEMA)
    conn.execute("CREATE TABLE IF NOT EXISTS township_page_html (url TEXT PRIMARY KEY, html TEXT NOT NULL)")
    sess = sess or _session()
    stats = {"added": 0, "updated": 0, "unchanged": 0, "duplicate": 0, "failed": 0}
    for path, title in SITE_PAGES.items():
        url = _fix_url(BASE + path)
        try:
            r = _get(sess, url)
            ok = r.status_code == 200 and "evo_interior_content" in r.text
        except Exception as e:  # one unreadable page must not stop the rest
            log.warning("page %s: %s", path, e)
            ok = False
        if not ok:
            stats["failed"] += 1
            continue
        body, links = page_text(r.text)
        stats[store_page(conn, url, title, body, links)] += 1
        if path in ROSTER_PAGES:            # kept so the roster can be re-read without the network
            conn.execute("INSERT OR REPLACE INTO township_page_html VALUES (?,?)", (url, r.text))
        conn.commit()
        time.sleep(REQUEST_DELAY_S)
    stats["roster_rows"] = rebuild_roster(conn)
    conn.commit()
    return stats


def discover_notices(conn: sqlite3.Connection, sess=None) -> dict[str, int]:
    """Record each notice file not seen before (a URL is never added twice; identical bytes under another
    URL are caught by SHA-256 when fetched)."""
    init_scrape_schema(conn)
    sess = sess or _session()
    before = conn.execute("SELECT COUNT(*) FROM remote_documents").fetchone()[0]
    listed = 0
    pages = dict(NOTICE_PAGES)
    try:
        hub = _get(sess, _fix_url(BASE + "/publicnotices"))
        if hub.status_code == 200:
            for href in re.findall(r'href="([^"]+)"', hub.text):
                m = _NOTICE_YEAR_HREF.search(href.split("?")[0])
                if m:
                    year = re.search(r"20\d{2}", m.group(1)).group(0)
                    pages["/" + m.group(1)] = f"{year} Public Notices"
    except Exception as e:
        log.warning("public notices hub: %s", e)
    for path, page_title in pages.items():
        try:
            r = _get(sess, _fix_url(BASE + path))
        except Exception as e:
            log.warning("notices page %s: %s", path, e)
            continue
        if r.status_code != 200:
            continue
        links = notice_links(r.text, page_title)
        listed += len(links)
        conn.executemany("INSERT OR IGNORE INTO remote_documents (url, source, meeting_date, meeting_id, "
                         "meeting_title, doc_type, title, status) VALUES (?,?,?,?,?,?,?,?)",
                         [(u, SOURCE, None, None, page_title, DocumentType.PUBLIC_NOTICE.value, t, "pending")
                          for u, t in links])
        conn.commit()
        time.sleep(REQUEST_DELAY_S)
    after = conn.execute("SELECT COUNT(*) FROM remote_documents").fetchone()[0]
    return {"listed": listed, "new_links": after - before}


def sync(conn: sqlite3.Connection | None = None, ingest: bool = True, files: bool = True) -> dict:
    from boc_ingest import ingest_all
    from boc_scrape import download_pending
    conn = conn or connect()
    sess = _session()
    out: dict = {"pages": read_pages(conn, sess)}
    if files:
        out["notices"] = discover_notices(conn, sess)
        out["download"] = download_pending(conn)
        if ingest:
            out["ingest"] = ingest_all(types={DocumentType.PUBLIC_NOTICE.value})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pages-only", action="store_true", help="only the pages and the roster")
    ap.add_argument("--discover-only", action="store_true", help="record new notice files without fetching")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    conn = connect()
    if a.discover_only:
        print(json.dumps({"pages": read_pages(conn), "notices": discover_notices(conn)}, default=str))
        return
    print(json.dumps(sync(conn, files=not a.pages_only), default=str))


if __name__ == "__main__":
    main()
