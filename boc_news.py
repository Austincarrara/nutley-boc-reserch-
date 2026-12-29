"""Township news releases (the News pages of nutleynj.org): the Township's own public statements -- Sunshine
notices of Board meetings, statements by the Mayor and commissioners on litigation, redevelopment and the budget,
and notices to residents.

Each post is stored once, as a one-page document of type 'news' (source_file '<published date>_news_<post id>.html')
whose text is the post's title, its 'Published on' line and its body, so the agent can search and quote it like any
other Township record. Its SHA-256 (of that text) is logged in processed_files: a post whose text matches one already
stored is recorded as a duplicate and not added again, and a post the Township later edits replaces the stored copy.
Posts are not Board records and carry no votes; their dates are the publication dates the Township prints.

usage: python boc_news.py            # every listing page (BOC_NEWS_ALL_PAGES, default true)
       python boc_news.py --all      # walk every listing page again
       python boc_news.py --show     # list the stored posts that concern the Board
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import logging
import re
import sqlite3
import time

from pydantic import BaseModel

from boc_db import connect
from boc_law import LAW_SCHEMA, extract_citations, store_citations
from boc_models import DocumentMeta, DocumentType, ExtractedDocument, PageText
from boc_rag import build_chunks, index_chunks
from boc_scrape import REQUEST_DELAY_S, _get, _session

log = logging.getLogger("boc_news")

LISTING = "https://www.nutleynj.org/news/category/437/"
POST_URL = "https://www.nutleynj.org/news/post/{}/"

SCHEMA = """
CREATE TABLE IF NOT EXISTS township_news (
    post_id       INTEGER PRIMARY KEY,
    url           TEXT NOT NULL,
    title         TEXT NOT NULL,
    published_on  TEXT,             -- ISO date of the post's 'Published on' line
    source_file   TEXT,             -- the stored document (NULL for a duplicate)
    sha256        TEXT,
    duplicate_of  INTEGER,          -- the stored post with the same text
    board_related INTEGER NOT NULL, -- names the Board, a commissioner's office, a measure or Board business
    links         TEXT,             -- the documents and pages the post links to, one per line
    retrieved_on  TEXT NOT NULL
);
"""

# Board business a post can concern; weather alerts, events and the like do not.
BOARD_WORDS = re.compile(
    r"(?i)\bboard\s+of\s+commissioners\b|\bcommissioners?\b|\bsunshine\s+notice\b|\bordinances?\b|\bresolutions?\b"
    r"|\bbudget\b|\btax(?:es|\s+rate|\s+levy|\s+appeal)?\b|\bredevelop\w*|\bPILOT\b|\babatement\b|\blawsuit\b"
    r"|\blitigation\b|\bcourt\b|\bappeal\w*|\bsettlement\b|\bcontract\b|\bbond\w*\b|\bgrant\b|\breorgani[sz]ation\b"
    r"|\belection\b|\bswor[en]\b|\bplanning\s+board\b|\bzoning\b|\baffordable\s+housing\b|\baudit\b")


class NewsPost(BaseModel):
    post_id: int
    url: str
    title: str
    published_on: dt.date | None
    body: str
    links: list[str] = []

    @property
    def text(self) -> str:
        date = f"Published on {self.published_on.strftime('%B %d, %Y')}" if self.published_on else "Publication date not shown"
        return f"{self.title}\n{date}\n{self.body}".strip()

    @property
    def source_file(self) -> str:
        return f"{self.published_on.isoformat() if self.published_on else 'undated'}_news_{self.post_id}.html"


def _div_block(doc: str, start: int) -> str:
    """The HTML of the <div> that opens at `start`, up to its matching </div>."""
    depth, i = 0, start
    for m in re.finditer(r"<div\b|</div\s*>", doc[start:], re.I):
        depth += 1 if m.group(0).lower().startswith("<div") else -1
        if depth == 0:
            return doc[start:start + m.end()]
        i = start + m.end()
    return doc[start:i]


def _text(fragment: str) -> tuple[str, list[str]]:
    """Plain text of an HTML fragment, a line per paragraph, list item or break; and the links it carries."""
    links = [html.unescape(h) for h in re.findall(r"""<a\b[^>]*\bhref\s*=\s*["']([^"']+)["']""", fragment, re.I)]
    t = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>", " ", fragment)
    t = re.sub(r"(?i)<br\s*/?>|</(?:p|h\d|div|tr|table|ul|ol)\s*>", "\n", t)     # (each <li> starts its line)
    t = re.sub(r"(?i)<li\b[^>]*>", "\n- ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    lines = [re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in t.split("\n")]
    out: list[str] = []
    for ln in lines:
        if ln or (out and out[-1]):
            out.append(ln)
    return "\n".join(out).strip(), list(dict.fromkeys(links))


def parse_post(doc: str, post_id: int) -> NewsPost | None:
    """A post page: its title (the page heading), 'Published on' date and body column. None if it has no body."""
    tm = re.search(r'(?is)<div\s+id="evo_interior_title"[^>]*>(.*?)</div>', doc)
    title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", tm.group(1)))).strip() if tm else ""
    dm = re.search(r"Published on ([A-Z][a-z]+ \d{1,2}, \d{4})", doc)
    published = dt.datetime.strptime(dm.group(1), "%B %d, %Y").date() if dm else None
    bm = re.search(r'<div\b[^>]*class="[^"]*\bv2_news_post_body_column\b[^"]*"', doc) or \
        re.search(r'<div\b[^>]*class="[^"]*\bwrapper-newspost\b[^"]*"', doc)
    if not bm:
        return None
    body, links = _text(_div_block(doc, bm.start()))
    body = re.sub(r"^Published on [A-Z][a-z]+ \d{1,2}, \d{4}\s*", "", body)
    if not (title or body):
        return None
    return NewsPost(post_id=post_id, url=POST_URL.format(post_id), title=title or f"News post {post_id}",
                    published_on=published, body=body, links=links)


# A notice of a Board meeting: 'Sunshine Notice: Board of Commissioners 2025 Budget Workshop Meeting', 'Special BOC
# Executive Session Meeting - Tuesday, December 10, 2024 @ 11am', 'Sunshine Notice: Joint Meeting of the Board of
# Education and the Board of Commissioners' (not one for the Planning Board or Zoning Board alone).
_NOTICE_TITLE = re.compile(r"(?i)sunshine|special|workshop|executive\s+session|joint\s+meeting|date\s+change|time\s+change"
                           r"|\bmoved\s+to\b")
_BOARD_BODY = re.compile(r"(?i)board\s+of\s+commissioners|\bBOC\b|governing\s+body")
_WEEKDAY_DATE = re.compile(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+([A-Z][a-z]+)\.?\s+"
                           r"(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?")
_BOARD_MEETS = re.compile(r"(?i)quorum\s+of\s+the\s+governing\s+body|board\s+of\s+commissioners\s+(?:will|may)\s+hold"
                          r"|regular\s+public\s+meeting\s+of\s+the\s+board\s+of\s+commissioners")
_CHANGED_TO = re.compile(r"(?i)\b(?:has\s+been\s+)?(?:changed|moved|rescheduled)\s+to\s+")


def notice_meeting(title: str, text: str, published: dt.date | None) -> tuple[dt.date, str] | None:
    """The Board meeting a Sunshine notice announces, and its wording: for a date or time change, the new date
    ('the regular public meeting ... for Wednesday, July 5, 2023 has been changed to Thursday, July 6 at 7:00 PM',
    2023-06-09); otherwise the first weekday date in the title or notice. None if the post is not such a notice."""
    if not _NOTICE_TITLE.search(title):
        return None
    # the Board named in the title, or the notice saying the Board meets ('ANCHOR Program Workshop', 2023-01-30, is
    # a session for residents, not a Board meeting)
    if not (_BOARD_BODY.search(title) or _BOARD_MEETS.search(text)):
        return None
    body = title + "\n" + text
    dates: list[tuple[int, dt.date]] = []
    year = published.year if published else None
    for m in _WEEKDAY_DATE.finditer(body):
        y = int(m.group(3)) if m.group(3) else year
        if y is None:
            continue
        try:
            d = dt.datetime.strptime(f"{m.group(1)[:3]} {m.group(2)} {y}", "%b %d %Y").date()
        except ValueError:
            continue
        year = d.year
        dates.append((m.start(), d))
    if not dates:
        return None
    ch = _CHANGED_TO.search(body)
    after = [(p, d) for p, d in dates if ch and p >= ch.end()]
    pos, day = after[0] if after else dates[0]
    start = max(body.rfind(".", 0, pos), body.rfind("\n", 0, pos), body.rfind(";", 0, pos)) + 1
    k = body.rfind("PLEASE TAKE NOTICE", 0, pos)          # ('... Chapter 231, P.L. 1975, the regular ...')
    if 0 <= k and pos - k < 500 and "\n" not in body[k:pos]:
        start = k
    end = min([i for i in (body.find(";", pos), body.find("\n", pos)) if i >= 0] or [len(body)])
    return day, re.sub(r"\s+", " ", body[start:end]).strip()[:300]


def listing_ids(doc: str) -> list[int]:
    """Post ids on a listing page, in the order shown (newest first)."""
    return [int(x) for x in dict.fromkeys(re.findall(r"/news/post/(\d+)/", doc))]


def discover(sess, all_pages: bool) -> list[int]:
    ids: list[int] = []
    page = 1
    while True:
        url = LISTING if page == 1 else f"{LISTING}?p={page}"
        r = _get(sess, url)
        found = [i for i in listing_ids(r.text) if i not in ids] if r.status_code == 200 else []
        if not found:
            break
        ids += found
        if not all_pages:
            break
        page += 1
        time.sleep(REQUEST_DELAY_S)
    return ids


def store(conn: sqlite3.Connection, post: NewsPost) -> str:
    """Store a post; 'added', 'updated', 'unchanged' or 'duplicate'."""
    conn.executescript(SCHEMA)
    conn.executescript(LAW_SCHEMA)
    text = post.text
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    src = post.source_file
    related = int(bool(BOARD_WORDS.search(text)))
    now = dt.datetime.now().isoformat(timespec="seconds")
    prev = conn.execute("SELECT sha256, source_file FROM township_news WHERE post_id = ?", (post.post_id,)).fetchone()
    if prev and prev[0] == sha:
        return "unchanged"
    other = conn.execute("SELECT source_file FROM processed_files WHERE sha256 = ?", (sha,)).fetchone()
    if other and other[0] != src:
        dup = conn.execute("SELECT post_id FROM township_news WHERE source_file = ?", (other[0],)).fetchone()
        conn.execute("INSERT OR REPLACE INTO township_news VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (post.post_id, post.url, post.title, post.published_on and post.published_on.isoformat(), None,
                      sha, dup[0] if dup else None, related, "\n".join(post.links), now))
        return "duplicate"
    old_src = prev[1] if prev else None
    for s in {src, old_src} - {None}:
        conn.execute("DELETE FROM processed_files WHERE source_file = ?", (s,))
        conn.execute("DELETE FROM pages WHERE source_file = ?", (s,))
        conn.execute("DELETE FROM law_citations WHERE source_file = ?", (s,))
        if s != src:
            index_chunks(conn, s, [])
    conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, "
                 "page_count, ocr_pages, doc_format) VALUES (?,?,?,?,?,?,?,?,?)",
                 (sha, src, post.url, None, DocumentType.NEWS.value, post.title, 1, 0, "text"))
    pages = [PageText(page_number=1, text=text, ocr=False)]
    conn.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,?)", (src, 1, text, 0))
    store_citations(conn, src, None, extract_citations(pages), {})
    meta = DocumentMeta(source_file=src, meeting_date=None, document_type=DocumentType.NEWS, title=post.title)
    index_chunks(conn, src, build_chunks(ExtractedDocument(meta=meta, sha256=sha, pages=pages)))
    conn.execute("INSERT OR REPLACE INTO township_news VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (post.post_id, post.url, post.title, post.published_on and post.published_on.isoformat(), src, sha,
                  None, related, "\n".join(post.links), now))
    return "updated" if prev else "added"


def sync(conn: sqlite3.Connection | None = None, all_pages: bool | None = None, sess=None) -> dict[str, int]:
    """Fetch the posts not yet stored (on a first run, or with all_pages, from every listing page; otherwise from
    the newest page) and store them. Posts already stored are fetched again only when listed on the newest page,
    so an edit made soon after posting is picked up."""
    conn = conn or connect()
    conn.executescript(SCHEMA)
    sess = sess or _session()
    known = {r[0] for r in conn.execute("SELECT post_id FROM township_news")}
    from boc_config import get_settings
    s = get_settings()
    if all_pages is None:
        all_pages = s.news_all_pages or not known
    ids = discover(sess, all_pages)
    newest = set(ids) if s.news_recheck_all else set(ids[:60])
    stats = {"listed": len(ids), "added": 0, "updated": 0, "unchanged": 0, "duplicate": 0, "failed": 0}
    for pid in ids:
        if pid in known and pid not in newest:
            continue
        try:
            r = _get(sess, POST_URL.format(pid))
            post = parse_post(r.text, pid) if r.status_code == 200 else None
        except Exception as e:  # one unreadable post must not stop the rest
            log.warning("news post %s: %s", pid, e)
            post = None
        if post is None:
            stats["failed"] += 1
        else:
            stats[store(conn, post)] += 1
            conn.commit()
        time.sleep(REQUEST_DELAY_S)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--all", action="store_true", help="walk every listing page")
    ap.add_argument("--show", action="store_true", help="list stored posts that concern the Board")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = connect()
    if a.show:
        conn.executescript(SCHEMA)
        for r in conn.execute("SELECT published_on, post_id, title FROM township_news WHERE board_related = 1 "
                              "AND duplicate_of IS NULL ORDER BY published_on"):
            print(" | ".join(str(x) for x in r))
        return
    print(sync(conn, all_pages=True if a.all else None))


if __name__ == "__main__":
    main()
