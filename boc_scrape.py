"""Discovery and download of every Board of Commissioners document.

Two official sources:

* **Current portal** (2016 → today): ``/meetings/get_list`` JSON endpoint used by the
  calendar at https://www.nutleynj.org/meetings/691/ (calendar id 691 = BoC).
* **Archive** (2008 → 2020): static tables on
  https://www.nutleynj.org/meeting-agendas-and-minutes (Board of Commissioners section).

Every discovered link is recorded in the ``remote_documents`` table. Downloads are
de-duplicated twice: by URL (never fetched twice) and by SHA-256 of the bytes (identical
files published under two URLs are stored once; the second URL is recorded as an alias).
Audio / video links are catalogued in ``media_links``. ``boc_media.py`` downloads and
transcribes them; the recordings themselves are not kept.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import logging
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from boc_config import get_settings
from boc_db import connect
from boc_models import DocumentType

log = logging.getLogger(__name__)

BASE = "https://www.nutleynj.org"
PORTAL_LIST = BASE + "/meetings/get_list"
PORTAL_YEARS = BASE + "/meetings/get_start_and_end_years"
ARCHIVE_URL = BASE + "/meeting-agendas-and-minutes"
BOC_CALENDAR_ID = 691
USER_AGENT = "nutley-boc-research-agent/1.0 (public records indexer)"
REQUEST_DELAY_S = 1.0  # be polite to the township's server

SCRAPE_SCHEMA = """
CREATE TABLE IF NOT EXISTS remote_documents (
    url           TEXT PRIMARY KEY,
    source        TEXT NOT NULL,          -- portal | archive
    meeting_date  TEXT,
    meeting_id    TEXT,
    meeting_title TEXT,
    doc_type      TEXT NOT NULL,
    title         TEXT NOT NULL,
    local_file    TEXT,                   -- file name under data/pdfs (shared by duplicates)
    sha256        TEXT,
    status        TEXT NOT NULL DEFAULT 'pending',  -- pending | downloaded | duplicate | failed | not_pdf
    error         TEXT,
    discovered_at TEXT NOT NULL DEFAULT (datetime('now')),
    fetched_at    TEXT
);
CREATE INDEX IF NOT EXISTS ix_remote_status ON remote_documents(status);
CREATE INDEX IF NOT EXISTS ix_remote_sha ON remote_documents(sha256);

CREATE TABLE IF NOT EXISTS media_links (
    url           TEXT PRIMARY KEY,
    source        TEXT NOT NULL,
    meeting_date  TEXT,
    meeting_id    TEXT,
    kind          TEXT NOT NULL,          -- audio | video
    title         TEXT
);

CREATE TABLE IF NOT EXISTS meetings (
    meeting_key   TEXT PRIMARY KEY,       -- portal:<id> or archive:<date>
    source        TEXT NOT NULL,
    meeting_date  TEXT NOT NULL,
    title         TEXT,
    cancelled     INTEGER NOT NULL DEFAULT 0,
    location      TEXT,
    doc_count     INTEGER NOT NULL DEFAULT 0
);
"""


@dataclass
class DocRef:
    url: str
    source: str
    meeting_date: dt.date | None
    meeting_id: str | None
    meeting_title: str
    doc_type: DocumentType
    title: str


@dataclass
class MediaRef:
    url: str
    source: str
    meeting_date: dt.date | None
    meeting_id: str | None
    kind: str
    title: str


@dataclass
class MeetingRef:
    key: str
    source: str
    meeting_date: dt.date
    title: str
    cancelled: bool
    location: str
    doc_count: int


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def _get(sess: requests.Session, url: str, **kw) -> requests.Response:
    last: Exception | None = None
    for attempt in range(4):
        try:
            r = sess.get(url, timeout=120, **kw)
            if r.status_code >= 500:
                raise requests.HTTPError(f"{r.status_code}")
            return r
        except (requests.RequestException,) as e:  # network hiccup: back off and retry
            last = e
            time.sleep(2 ** attempt * 2)
    raise RuntimeError(f"GET failed after retries: {url}: {last}")


def _fix_url(href: str) -> str:
    href = href.strip().replace("http://https://", "https://").replace("https://https://", "https://")
    url = urljoin(BASE + "/", href)
    p = urlparse(url)
    # Encode spaces etc. in the path without double-encoding existing escapes.
    return p._replace(path=quote(unquote(p.path), safe="/%()&,'+-_.~")).geturl()


def classify(key_or_column: str, title: str) -> DocumentType:
    k, t = key_or_column.lower(), title.lower()
    if "proclamation" in t:
        return DocumentType.PROCLAMATION
    if "agenda" in k:
        return DocumentType.AGENDA
    if "minute" in k:
        return DocumentType.MINUTES
    if "ordinance" in k:
        return DocumentType.ORDINANCE
    if "resolution" in k:
        return DocumentType.RESOLUTION
    if "bill" in k:
        return DocumentType.BILL_LIST
    if "report" in k:
        return DocumentType.REPORT
    if "attachment" in k:
        # Attachments are often ordinances/resolutions posted ad hoc; classify by title.
        # Early-2021 bill lists and department reports were posted as attachments too.
        for word, dtp in (("ord", DocumentType.ORDINANCE), ("resolution", DocumentType.RESOLUTION),
                          ("minute", DocumentType.MINUTES), ("agenda", DocumentType.AGENDA),
                          (r"bill\s*list", DocumentType.BILL_LIST), ("report", DocumentType.REPORT)):
            if re.search(r"\b" + word, t):
                return dtp
        return DocumentType.ATTACHMENT
    return DocumentType.OTHER


# ---------------------------------------------------------------------------
# Portal (2016+)
# ---------------------------------------------------------------------------

def portal_years(sess: requests.Session) -> list[int]:
    r = _get(sess, PORTAL_YEARS)
    return sorted(json.loads(r.text)["years"])


def discover_portal(sess: requests.Session, years: list[int] | None = None,
                    start: dt.date | None = None, end: dt.date | None = None
                    ) -> tuple[list[MeetingRef], list[DocRef], list[MediaRef]]:
    meetings: list[MeetingRef] = []
    docs: list[DocRef] = []
    media: list[MediaRef] = []
    if start and end:
        ranges = [(start, end)]
    else:
        ranges = [(dt.date(y, 1, 1), dt.date(y, 12, 31)) for y in (years or portal_years(sess))]
    for a, b in ranges:
        params = {
            "selected_calendar_ids": BOC_CALENDAR_ID, "start_date": a.strftime("%m/%d/%Y"),
            "end_date": b.strftime("%m/%d/%Y"), "search": "", "sort_order": "date_start",
            "current_webpage": "meeting",
        }
        r = _get(sess, PORTAL_LIST, params=params)
        time.sleep(REQUEST_DELAY_S)
        for m in json.loads(r.text or "[]"):
            mdate = dt.date.fromisoformat(m["start_date_short"])
            mid, mtitle = str(m["id"]), m.get("title", "")
            n = 0
            for key, val in m.items():
                if not key.endswith("_links") or key in ("calendar_links", "add_to_calendar_links"):
                    continue
                for html in val or []:
                    for a_ in BeautifulSoup(html, "html.parser").find_all("a", href=True):
                        url, title = _fix_url(a_["href"]), a_.get_text(strip=True)
                        if key in ("audio_links", "video_links"):
                            media.append(MediaRef(url, "portal", mdate, mid, key.split("_")[0], title))
                            continue
                        docs.append(DocRef(url, "portal", mdate, mid, mtitle, classify(key, title), title))
                        n += 1
            # Newer portal meetings put the recording in event_video_url, not in audio_links or video_links.
            video_url = (m.get("event_video_url") or "").strip()
            if video_url and re.search(r"youtu\.?be|youtube\.com|vimeo\.com|\.(?:mp4|m4a|mp3|wma)(?:$|\?)", video_url, re.I):
                media.append(MediaRef(_fix_url(video_url), "portal", mdate, mid, "video", "video"))
            # Video embeds sometimes live only in the description.
            for v in re.findall(r"https?://(?:www\.)?(?:youtu\.be|youtube\.com)/[^\s\"'<]+", m.get("description") or ""):
                media.append(MediaRef(v, "portal", mdate, mid, "video", "video"))
            meetings.append(MeetingRef(f"portal:{mid}", "portal", mdate, mtitle,
                                       "cancel" in mtitle.lower(), m.get("location") or "", n))
    return meetings, docs, media


# ---------------------------------------------------------------------------
# Archive (2008-2020)
# ---------------------------------------------------------------------------

_DATE_CELL = re.compile(r"([A-Za-z]+)\s+(\d{1,2})")


def _archive_date(cell_text: str, year: int) -> dt.date | None:
    m = _DATE_CELL.search(re.sub(r"^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*", "",
                                 cell_text.strip(), flags=re.I))
    if not m:
        return None
    for fmt in ("%B %d %Y", "%b %d %Y"):
        try:
            return dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {year}", fmt).date()
        except ValueError:
            continue
    return None


def discover_archive(sess: requests.Session) -> tuple[list[MeetingRef], list[DocRef], list[MediaRef]]:
    r = _get(sess, ARCHIVE_URL)
    soup = BeautifulSoup(r.text, "html.parser")
    meetings: list[MeetingRef] = []
    docs: list[DocRef] = []
    media: list[MediaRef] = []
    # The BoC section runs from its heading until the next board's heading.
    in_boc = False
    for el in soup.find_all(["h2", "h3", "table"]):
        txt = el.get_text(" ", strip=True)
        if el.name == "h2":
            in_boc = txt.lower().startswith("board of commissioners")
            continue
        if not in_boc:
            continue
        if el.name == "h3":
            year = int(txt) if txt.isdigit() else None
            continue
        if el.name == "table" and year:
            headers = [th.get_text(" ", strip=True) for th in el.find_all("th")]
            for tr in el.find_all("tr"):
                tds = tr.find_all("td")
                if not tds:
                    continue
                cell0 = tds[0].get_text(" ", strip=True)
                mdate = _archive_date(cell0, year)
                if not mdate:
                    continue
                n = 0
                for ci, td in enumerate(tds[1:], start=1):
                    col = headers[ci] if ci < len(headers) else ""
                    for a_ in td.find_all("a", href=True):
                        url, title = _fix_url(a_["href"]), a_.get_text(" ", strip=True)
                        if "nutleyschools" in url:
                            continue  # links to the Board of Education site are not BoC records
                        is_stream = re.search(r"youtu\.?be|vimeo\.com|granicus|swagit", url, re.I)
                        if (is_stream or re.search(r"\.(mp3|m4a|wav|mp4)$", url, re.I)
                                or "audio" in col.lower() and not url.lower().endswith(".pdf")):
                            kind = "video" if re.search(r"youtu|vimeo|video", url + title, re.I) else "audio"
                            media.append(MediaRef(url, "archive", mdate, None, kind, title))
                            continue
                        docs.append(DocRef(url, "archive", mdate, None, cell0, classify(col, title), title))
                        n += 1
                meetings.append(MeetingRef(f"archive:{mdate.isoformat()}", "archive", mdate, cell0,
                                           "cancel" in cell0.lower(), "", n))
    return meetings, docs, media


# ---------------------------------------------------------------------------
# Manifest + download
# ---------------------------------------------------------------------------

def init_scrape_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCRAPE_SCHEMA)


def record_discovery(conn: sqlite3.Connection, meetings: list[MeetingRef], docs: list[DocRef],
                     media: list[MediaRef]) -> int:
    """Insert newly discovered refs; returns how many document URLs are new."""
    init_scrape_schema(conn)
    before = conn.execute("SELECT COUNT(*) FROM remote_documents").fetchone()[0]
    conn.executemany(
        "INSERT OR IGNORE INTO remote_documents (url, source, meeting_date, meeting_id, meeting_title, doc_type, title)"
        " VALUES (?,?,?,?,?,?,?)",
        [(d.url, d.source, d.meeting_date.isoformat() if d.meeting_date else None, d.meeting_id,
          d.meeting_title, d.doc_type.value, d.title) for d in docs])
    conn.executemany(
        "INSERT OR IGNORE INTO media_links VALUES (?,?,?,?,?,?)",
        [(m.url, m.source, m.meeting_date.isoformat() if m.meeting_date else None, m.meeting_id, m.kind, m.title)
         for m in media])
    conn.executemany(
        "INSERT INTO meetings VALUES (?,?,?,?,?,?,?) ON CONFLICT(meeting_key) DO UPDATE SET "
        "title=excluded.title, cancelled=excluded.cancelled, location=excluded.location, doc_count=excluded.doc_count",
        [(m.key, m.source, m.meeting_date.isoformat(), m.title, int(m.cancelled), m.location, m.doc_count)
         for m in meetings])
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM remote_documents").fetchone()[0] - before


# ---------------------------------------------------------------------------
# Township finance pages (2008+): not tied to a meeting
# ---------------------------------------------------------------------------

FINANCE_PAGES = {
    "/budget-and-financial-documents": "Budget and Financial Documents",
    "/2019budget": "2019 Budget",
    "/AffordableHousingReports": "Affordable Housing Reports",
    "/bid-notices": "Bid Notices (bid results)",
}
_ANCHOR = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


def finance_docs_from_html(page_html: str, page_title: str) -> list[DocRef]:
    """PDF links on a finance page, one per URL. The link text is the title unless it is empty or has lost
    its year (the page splits some links), in which case the file name is used."""
    docs: list[DocRef] = []
    seen: set[str] = set()
    for href, inner in _ANCHOR.findall(page_html):
        href = html.unescape(href)
        if not re.search(r"\.pdf(?:$|[?#])", href, re.I):
            continue
        url = _fix_url(href)
        if url in seen:
            continue
        seen.add(url)
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", inner))).strip()
        fname = re.sub(r"\.pdf$", "", Path(unquote(urlparse(url).path)).name, flags=re.I)
        if not text or (not _YEAR.search(text) and _YEAR.search(fname)):
            text = fname
        if page_title.startswith("Bid") and "bid" not in text.lower():
            text = f"Bid tally - {text}"
        docs.append(DocRef(url, "finance", None, None, page_title, DocumentType.FINANCIAL, text))
    return docs


def discover_finance(sess: requests.Session) -> list[DocRef]:
    docs: list[DocRef] = []
    seen: set[str] = set()
    for path, page_title in FINANCE_PAGES.items():
        try:
            r = _get(sess, BASE + path)
        except Exception as e:  # a missing page should not stop the meeting sync
            log.warning("finance page %s unavailable: %s", path, e)
            continue
        for d in finance_docs_from_html(r.text, page_title):
            if d.url not in seen:
                seen.add(d.url)
                docs.append(d)
    return docs


def local_name(meeting_date: str | None, doc_type: str, title: str, url: str) -> str:
    stem = re.sub(r"\.pdf$", "", title or Path(urlparse(url).path).name, flags=re.I)
    stem = re.sub(r"[^A-Za-z0-9.-]+", "_", stem).strip("_")[:80] or "document"
    tag = hashlib.sha1(url.encode()).hexdigest()[:6]   # keeps names unique per URL
    return f"{meeting_date or 'undated'}_{doc_type}_{stem}_{tag}.pdf"


def _host_lane(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return "s3" if host.endswith("amazonaws.com") else "town"


def _fetch(sess: requests.Session, url: str, polite: bool) -> tuple[str, bytes | None, str]:
    """Network part only (runs in worker threads). Returns (url, body or None, info)."""
    try:
        r = _get(sess, url)
        if polite:
            time.sleep(REQUEST_DELAY_S)
        if r.status_code != 200:
            return url, None, f"HTTP {r.status_code}"
        return url, r.content, r.headers.get("content-type", "")[:100]
    except Exception as e:  # recorded as failed; retried on the next run
        return url, None, f"ERROR {e}"[:300]


def download_pending(conn: sqlite3.Connection, limit: int | None = None,
                     pdf_dir: Path | None = None, s3_workers: int = 6) -> dict[str, int]:
    """Fetch every 'pending' document once and de-duplicate identical bytes by SHA-256.

    Files on Amazon S3 are fetched in parallel; files on the township's own server are
    fetched one at a time with a delay. All database writes happen on this thread.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    pdf_dir = Path(pdf_dir or get_settings().pdf_dir)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    stats = {"downloaded": 0, "duplicate": 0, "failed": 0, "not_pdf": 0}
    rows = conn.execute(
        "SELECT url, meeting_date, doc_type, title FROM remote_documents WHERE status = 'pending' "
        "ORDER BY meeting_date DESC" + (f" LIMIT {int(limit)}" if limit else "")).fetchall()
    meta = {r[0]: r for r in rows}
    s3_sess, town_sess = _session(), _session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=s3_workers, pool_maxsize=s3_workers)
    s3_sess.mount("https://", adapter)
    with ThreadPoolExecutor(max_workers=s3_workers) as s3_pool, ThreadPoolExecutor(max_workers=1) as town_pool:
        futures = [
            (s3_pool.submit(_fetch, s3_sess, u, False) if _host_lane(u) == "s3"
             else town_pool.submit(_fetch, town_sess, u, True))
            for u in meta
        ]
        for fut in as_completed(futures):
            url, body, info = fut.result()
            _, mdate, dtype, title = meta[url]
            if body is None:
                conn.execute("UPDATE remote_documents SET status='failed', error=? WHERE url=?", (info, url))
                stats["failed"] += 1
            elif not body.startswith(b"%PDF"):
                conn.execute("UPDATE remote_documents SET status='not_pdf', error=?, fetched_at=datetime('now') "
                             "WHERE url=?", (info, url))
                stats["not_pdf"] += 1
            else:
                sha = hashlib.sha256(body).hexdigest()
                dup = conn.execute("SELECT local_file FROM remote_documents WHERE sha256 = ? AND status = 'downloaded'",
                                   (sha,)).fetchone()
                if dup:
                    conn.execute("UPDATE remote_documents SET status='duplicate', sha256=?, local_file=?, "
                                 "fetched_at=datetime('now') WHERE url=?", (sha, dup[0], url))
                    stats["duplicate"] += 1
                else:
                    name = local_name(mdate, dtype, title, url)
                    (pdf_dir / name).write_bytes(body)
                    conn.execute("UPDATE remote_documents SET status='downloaded', sha256=?, local_file=?, "
                                 "fetched_at=datetime('now') WHERE url=?", (sha, name, url))
                    stats["downloaded"] += 1
            conn.commit()
            done = sum(stats.values())
            if done % 100 == 0:
                log.warning("download progress: %d/%d %s", done, len(meta), stats)
    return stats


def discover_all(conn: sqlite3.Connection, sess: requests.Session | None = None) -> dict[str, int]:
    sess = sess or _session()
    pm, pd, pmed = discover_portal(sess)
    am, ad, amed = discover_archive(sess)
    fd = discover_finance(sess)
    new = record_discovery(conn, pm + am, pd + ad + fd, pmed + amed)
    return {"portal_meetings": len(pm), "portal_docs": len(pd), "archive_meetings": len(am),
            "archive_docs": len(ad), "finance_docs": len(fd), "media": len(pmed) + len(amed), "new_doc_urls": new}


if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="Discover and download all Nutley BoC documents")
    ap.add_argument("--discover-only", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    c = connect()
    init_scrape_schema(c)
    print(discover_all(c))
    if not args.discover_only:
        print(download_pending(c, limit=args.limit))
