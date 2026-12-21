"""Nutley's commissioner elections (Walsh Act: five commissioners elected at large, every four years in May), from
the Essex County Clerk: the Clerk's own results pages for 2008, 2012 and 2016, and the results site the Clerk links
to (results.enr.clarityelections.com) for 2020 and 2024. An outside record: not a Township document.

Each candidate's line is stored with the address it was read from, the line as the page prints it and the page's
own dates. Whether a candidate sat on the Board after the election is read from the Board's records
(``member_terms``), never inferred from the ranking. The results site never marked its 2020 and 2024 uploads final
(2024: 20 of 21 districts counted; 2020: 1 of 2 counting units), so those counts carry that status.

    python boc_elections.py            # fetch what is not saved yet, parse, store (each source once, by SHA-256)
    python boc_elections.py --show     # print what is stored
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import html
import json
import logging
import re
import sqlite3
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from boc_db import connect

log = logging.getLogger("boc_elections")

RAW_DIR = Path(__file__).resolve().parent / "data" / "outside" / "elections"
CONTEST = "Nutley For Commissioner"
SEATS = 5
UA = "Mozilla/5.0 (public-records research script)"

# (election year, kind, address): the Clerk's page for each year, or the results site's election number
SOURCES = [
    (2008, "county", "https://www.essexclerk.com/Election/View/19"),
    (2012, "county", "https://www.essexclerk.com/Election/View/41"),
    (2016, "county", "https://www.essexclerk.com/Election/View/62"),
    (2020, "clarity", "https://results.enr.clarityelections.com/NJ/Essex/103451/"),
    (2024, "clarity", "https://results.enr.clarityelections.com/NJ/Essex/121184/"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS election_contests (
    election_date TEXT NOT NULL,      -- as the source gives it (ISO)
    election TEXT NOT NULL,           -- the source's title
    contest TEXT NOT NULL,            -- 'Nutley For Commissioner'
    reporting TEXT NOT NULL,          -- districts or counting units reported, as printed ('20/20')
    under_votes INTEGER,
    write_in INTEGER,
    total INTEGER,
    status TEXT NOT NULL,             -- how final the source says the count is
    source_url TEXT NOT NULL,
    last_updated TEXT NOT NULL,       -- the source's own 'Last Update' stamp
    sha256 TEXT NOT NULL,
    retrieved_on TEXT NOT NULL,
    PRIMARY KEY (election_date, contest)
);
CREATE TABLE IF NOT EXISTS election_results (
    election_date TEXT NOT NULL,
    contest TEXT NOT NULL,
    candidate TEXT NOT NULL,          -- as printed
    member_key TEXT,                  -- the Board member the candidate is (member_terms), by first and last name
    votes INTEGER NOT NULL,
    percent REAL,
    place INTEGER NOT NULL,           -- by votes among the named candidates (ties share a place)
    seated_after INTEGER,             -- 1 when member_terms has the candidate on the Board 30 days after the election
    quote TEXT NOT NULL,              -- the candidate's line as the source prints it
    PRIMARY KEY (election_date, contest, candidate)
);
"""

_LINE = re.compile(r"(?:NP\s+|NON\s+)?-\s+(.+?)\s+([\d,]+)\s+([\d.]+)%")


@dataclass
class Contest:
    election_date: str
    election: str
    reporting: str
    status: str
    last_updated: str
    candidates: list[tuple[str, int, float | None, str]]     # name, votes, percent, quote
    under_votes: int | None = None
    write_in: int | None = None
    total: int | None = None


def _int(s: str) -> int:
    return int(s.replace(",", ""))


def parse_county_page(raw: str) -> Contest:
    """The Clerk's results page: the second 'Nutley For Commissioner' (the first is the page's list of contests)."""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))
    head = re.search(r"Essex County Clerk's Office\s+(.{4,80}?)\s+Election Date:\s*(\d{2})/(\d{2})/(\d{4})\s+"
                     r"Last Update:\s*([\d/]+ [\d:]+ [AP]M)", text)
    if not head:
        raise ValueError("no election title and date on the page")
    at = [m.start() for m in re.finditer(CONTEST, text)]
    if len(at) < 2:
        raise ValueError("no Nutley commissioner contest on the page")
    block = text[at[1]:]
    block = block[:block.find(" Total ", block.find("Write-In")) + 40]
    rep = re.match(rf"{CONTEST}\s+(\d+/\d+)", block)
    under = re.search(r"Under Votes\s+([\d,]+)", block)
    wi = re.search(r"Write-In\s+([\d,]+)", block)
    tot = re.search(r"Total\s+([\d,]+)", block[block.find("Write-In"):])
    body = block[block.find("Vote Count Percent") + len("Vote Count Percent"):block.find("Write-In")]
    cands = [(m.group(1).strip(), _int(m.group(2)), float(m.group(3)), m.group(0).strip())
             for m in _LINE.finditer(body)]
    return Contest(f"{head.group(4)}-{head.group(2)}-{head.group(3)}", head.group(1).strip(),
                   rep.group(1) if rep else "", "Essex County Clerk results page", head.group(5), cands,
                   _int(under.group(1)) if under else None, _int(wi.group(1)) if wi else None,
                   _int(tot.group(1)) if tot else None)


def _json(b: bytes) -> object:
    return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)


def parse_clarity(summary: bytes, settings: bytes) -> Contest:
    """The results site's summary.json and electionsettings.json for one election."""
    s = _json(settings)
    det = s["settings"]["electiondetails"]
    m, d, y = (int(x) for x in det["electiondate"].split("/"))
    contest = next(c for c in _json(summary) if re.search(r"(?i)nutley", c.get("C", "")) and
                   re.search(r"(?i)commissioner", c.get("C", "")))
    cands, wi = [], None
    for name, votes, pct in zip(contest["CH"], contest["V"], contest["PCT"]):
        if re.fullmatch(r"(?i)write-?in", name.strip()):
            wi = int(votes)
            continue
        cands.append((re.sub(r"^(?:NON|NP)\s*-\s*", "", name).strip(), int(votes), round(float(pct), 2),
                      f"{name.strip()} {int(votes):,} {float(pct):.2f}%"))
    final = det.get("chkisfinalupload")
    status = ("results site, marked final" if final is True else
              f"results site, not marked final ({contest.get('PR')} of {contest.get('TP')} reporting units counted)")
    return Contest(f"{y:04d}-{m:02d}-{d:02d}", det.get("internalname", ""), f"{contest.get('PR')}/{contest.get('TP')}",
                   status, s.get("websiteupdatedat", ""), cands, None, wi, sum(int(v) for v in contest["V"]))


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def fetch(year: int, kind: str, url: str) -> tuple[Contest, str, str]:
    """The contest, the SHA-256 of what was read and the address, from the saved copy when there is one."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if kind == "county":
        path = RAW_DIR / f"{year}_county.html"
        if not path.exists():
            path.write_bytes(_get(url))
        raw = path.read_bytes()
        return parse_county_page(raw.decode("utf-8", "replace")), hashlib.sha256(raw).hexdigest(), url
    summ, sett = RAW_DIR / f"{year}_summary.json", RAW_DIR / f"{year}_electionsettings.json"
    if not (summ.exists() and sett.exists()):
        ver = _get(url + "current_ver.txt").decode().strip()
        summ.write_bytes(_get(f"{url}{ver}/json/en/summary.json"))
        sett.write_bytes(_get(f"{url}{ver}/json/en/electionsettings.json"))
    a, b = summ.read_bytes(), sett.read_bytes()
    return parse_clarity(a, b), hashlib.sha256(a + b).hexdigest(), url


def member_key(conn: sqlite3.Connection, candidate: str) -> str | None:
    """The Board member a candidate is: same last name and same first name as a member_terms person."""
    words = [w for w in re.findall(r"[A-Za-z]+", re.sub(r"['\"(].*?['\")]", " ", candidate))
             if w.upper() not in {"DR", "JR", "SR", "II", "III", "IV"} and len(w) > 1]
    if len(words) < 2:
        return None
    first, last = words[0].upper(), words[-1].upper()
    for key, person in conn.execute("SELECT DISTINCT member_key, person FROM member_terms"):
        pw = [w.upper() for w in re.findall(r"[A-Za-z]+", person or "") if len(w) > 1]
        if pw and pw[0] == first and last in pw:
            return key
    return None


def seated_after(conn: sqlite3.Connection, key: str | None, candidate: str, election_date: str) -> int | None:
    """1 when the Board's records have the member on the Board 30 days after the election, 0 when they do not;
    None for a candidate who is not a Board member in the records."""
    if not key:
        return None
    first = re.findall(r"[A-Za-z]+", candidate)[0].upper()
    day = (dt.date.fromisoformat(election_date) + dt.timedelta(days=30)).isoformat()
    for person, start, end in conn.execute("SELECT person, start_date, end_date FROM member_terms WHERE member_key = ?",
                                           (key,)):
        if (person or "").upper().split()[0] == first and (start or "0000") <= day and (end or "9999") >= day:
            return 1
    return 0


def places(votes: list[int]) -> list[int]:
    return [1 + sum(v > x for v in votes) for x in votes]


def results_text(c: Contest, url: str) -> str:
    """The contest as read: a heading, then each candidate's line as the source prints it, then the totals; stored
    as a one-page outside record so an answer can quote it."""
    lines = [f"Nutley commissioner election results, {c.election} ({c.election_date})",
             f"{CONTEST} - reporting {c.reporting} - {c.status}" + (f" - last updated {c.last_updated}" if c.last_updated else "")]
    lines += [quote for _, _, _, quote in c.candidates]
    lines.append(f"Under votes: {c.under_votes:,} - write-in: {c.write_in:,} - total: {c.total:,}"
                 if c.under_votes is not None and c.write_in is not None and c.total is not None
                 else f"Total: {c.total:,}" if c.total is not None else "")
    lines.append(f"Source: {url}")
    return "\n".join(x for x in lines if x)


def store_document(conn: sqlite3.Connection, c: Contest, url: str) -> str:
    """The contest's text as an outside-record document (source_file 'outside_elections_<date>_nutley_commissioner.txt'),
    replaced when the text changes; logged by its SHA-256 like every other document."""
    import hashlib

    from boc_models import DocumentMeta, DocumentType, ExtractedDocument, PageText
    from boc_rag import build_chunks, index_chunks
    text = results_text(c, url)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    name = f"outside_elections_{c.election_date}_nutley_commissioner.txt"
    if conn.execute("SELECT 1 FROM processed_files WHERE sha256 = ? AND source_file = ?", (sha, name)).fetchone():
        return name
    conn.execute("DELETE FROM processed_files WHERE source_file = ?", (name,))
    conn.execute("DELETE FROM pages WHERE source_file = ?", (name,))
    title = f"Essex County Clerk: Nutley commissioner election results, {c.election_date}"
    conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, "
                 "page_count, ocr_pages, doc_format) VALUES (?,?,?,?,?,?,?,?,?)",
                 (sha, name, url, None, DocumentType.OUTSIDE.value, title, 1, 0, "text"))
    conn.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)", (name, 1, text))
    meta = DocumentMeta(source_file=name, meeting_date=None, document_type=DocumentType.OUTSIDE, title=title)
    index_chunks(conn, name, build_chunks(ExtractedDocument(meta=meta, sha256=sha,
                                                            pages=[PageText(page_number=1, text=text, ocr=False)])))
    return name


def store(conn: sqlite3.Connection, c: Contest, sha: str, url: str) -> int:
    conn.executescript(SCHEMA)
    now = dt.date.today().isoformat()
    store_document(conn, c, url)
    conn.execute("DELETE FROM election_results WHERE election_date = ? AND contest = ?", (c.election_date, CONTEST))
    conn.execute("INSERT OR REPLACE INTO election_contests VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (c.election_date, c.election, CONTEST, c.reporting, c.under_votes, c.write_in, c.total, c.status,
                  url, c.last_updated, sha, now))
    pl = places([v for _, v, _, _ in c.candidates])
    for (name, votes, pct, quote), p in zip(c.candidates, pl):
        key = member_key(conn, name)
        conn.execute("INSERT INTO election_results VALUES (?,?,?,?,?,?,?,?,?)",
                     (c.election_date, CONTEST, name, key, votes, pct, p,
                      seated_after(conn, key, name, c.election_date), quote))
    conn.commit()
    return len(c.candidates)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    conn = connect()
    conn.executescript(SCHEMA)
    if not a.show:
        for year, kind, url in SOURCES:
            try:
                c, sha, src = fetch(year, kind, url)
            except Exception as e:  # a source that cannot be read is reported, not guessed
                log.warning("%s: not read (%s)", url, e)
                continue
            log.info("%s %s: %d candidates, %s", c.election_date, c.election, store(conn, c, sha, src), c.status)
    for row in conn.execute("SELECT r.election_date, r.place, r.candidate, r.votes, r.member_key, r.seated_after, "
                            "c.status FROM election_results r JOIN election_contests c USING (election_date, contest) "
                            "ORDER BY r.election_date, r.place"):
        print(*row, sep=" | ")


if __name__ == "__main__":
    main()
