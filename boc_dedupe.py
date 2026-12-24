"""Find documents the Township posted more than once under different names, and count each once.

``processed_files`` (SHA-256) stops the same bytes from being ingested twice. The Township also
re-posts the same document as a *different* file, which the hash cannot catch:

* 2016-2020 resolution packets, agendas and proclamations are on both the current portal and the
  archive site, scanned or exported separately;
* an "Adopt" ordinance file is often the "Intro" file posted again, word for word;
* the file named for Ordinance 3525 (2023-07-18) is Ordinance 3524 again.

This module compares stored text and keeps one copy. Both rules are deliberately narrow:

``identical_text``   the normalized words of the two files are the same (any type, any date). The
                     earliest-dated copy is kept, so an "Adopt" file that only repeats the "Intro"
                     file never stands as evidence of its own.
``same_packet_ocr``  same meeting date and type, same page count, and either near-identical text
                     (5-word-shingle Jaccard >= 0.9) or, for resolution packets whose two OCR passes
                     differ, exactly the same resolution numbers and >= 0.6 shingle containment.
                     Ordinances and minutes never match this rule: different ordinances share most
                     of their words (salary ordinances for different years), and two transcripts of
                     one date are different sessions.

Part of a transcript can also be another meeting's (:func:`find_repeated_pages`): the reporter's file for August 6,
2013 breaks off in mid-sentence on page 29 and goes on with the last pages of April 25, 2013, 'MAYOR PETRACCO' written
over with 'DEPUTY MAYOR EVANS'. Votes, search chunks and law citations are not read from such pages.

A copy keeps its pages (the record of what was posted) and its ordinance header (the posting date),
but its search chunks, agenda items and law citations are removed so that search results and counts
see one copy. Certified vote grids read from two copies of the same form are reconciled separately by
:func:`dedupe_certified_votes`: one reading is kept, and a member whose marks differ between the
copies is moved to ``vote_exceptions`` (``source_conflict``) instead of being guessed.

    python boc_dedupe.py            # mark copies, reconcile votes, print what changed
"""

from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import logging
import re
import sqlite3
from collections import defaultdict

from boc_models import DocumentType, PageText
from boc_votes import page_measures

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS document_copies (
    source_file TEXT PRIMARY KEY,   -- a posted file whose text is another posted file again
    same_as     TEXT NOT NULL,      -- the copy kept for search and counts
    similarity  REAL NOT NULL,      -- 5-word-shingle Jaccard (1.0 for identical text)
    rule        TEXT NOT NULL       -- identical_text | same_packet_ocr
);
CREATE TABLE IF NOT EXISTS repeated_pages (
    source_file TEXT NOT NULL,      -- a transcript some of whose pages are an earlier meeting's transcript again
    page_number INTEGER NOT NULL,
    same_as     TEXT NOT NULL,      -- the earlier meeting's transcript
    same_page   INTEGER NOT NULL,   -- its page with most of the words
    similarity  REAL NOT NULL,      -- share of the page's 6-word runs that are on that page or the ones beside it
    PRIMARY KEY (source_file, page_number)
);
"""

_WORD = re.compile(r"[a-z0-9]+")
_MIN_CHARS = 200            # shorter texts (blank scans, cover sheets) are never called copies
_OCR_TYPES = ("resolution", "agenda", "proclamation", "minutes")


def _words(conn: sqlite3.Connection, src: str) -> list[str]:
    text = " ".join(r[0] for r in conn.execute(
        "SELECT text FROM pages WHERE source_file = ? ORDER BY page_number", (src,)))
    return _WORD.findall(text.lower())


def _shingles(words: list[str]) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + 5]) for i in range(max(0, len(words) - 4))}


def _resolution_numbers(conn: sqlite3.Connection, src: str, meeting_date: str | None) -> frozenset[str]:
    pages = [PageText(page_number=r[0], text=r[1], ocr=bool(r[2])) for r in conn.execute(
        "SELECT page_number, text, ocr FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
    year = int(meeting_date[:4]) if meeting_date else None
    return frozenset(page_measures(pages, DocumentType.RESOLUTION, year)[0].values())


def find_copies(conn: sqlite3.Connection) -> list[tuple[str, str, float, str]]:
    """Return (copy, kept, similarity, rule) for every posted file that repeats another one."""
    files = conn.execute(
        "SELECT source_file, meeting_date, document_type, page_count FROM processed_files "
        "WHERE document_type != 'law'").fetchall()
    meta = {f[0]: f for f in files}
    words = {f[0]: _words(conn, f[0]) for f in files}
    chars = {k: sum(map(len, w)) for k, w in words.items()}

    def keep_order(src: str) -> tuple:
        # earliest posting first; then a file posted as what it is (the Feb 2, 2010 minutes are also behind the
        # "Agenda" link of Feb 16, 2010); then the copy with more readable text; then a stable name order
        _, md, dtype, _ = meta[src]
        return (md or "9999", not src.startswith(f"{md}_{dtype}"), -chars[src], src)

    found: dict[str, tuple[str, float, str]] = {}
    by_hash: dict[str, list[str]] = defaultdict(list)
    for src, w in words.items():
        if chars[src] >= _MIN_CHARS:
            by_hash[hashlib.sha256(" ".join(w).encode()).hexdigest()].append(src)
    for group in by_hash.values():
        if len(group) > 1:
            kept, *copies = sorted(group, key=keep_order)
            for c in copies:
                found[c] = (kept, 1.0, "identical_text")

    groups: dict[tuple, list[str]] = defaultdict(list)
    for src, md, dtype, pages in files:
        if dtype in _OCR_TYPES and md and src not in found and chars[src] >= _MIN_CHARS:
            groups[(md, dtype, pages)].append(src)
    for (md, dtype, _), group in groups.items():
        if len(group) < 2:
            continue
        sh = {g: _shingles(words[g]) for g in group}
        nums = {g: _resolution_numbers(conn, g, md) for g in group} if dtype == "resolution" else {}
        for a, b in itertools.combinations(sorted(group, key=keep_order), 2):
            if a in found or b in found:
                continue
            inter = len(sh[a] & sh[b])
            jac = inter / max(1, len(sh[a] | sh[b]))
            cont = inter / max(1, min(len(sh[a]), len(sh[b])))
            same = jac >= 0.9 or (dtype == "resolution" and nums[a] and nums[a] == nums[b] and cont >= 0.6)
            if same:
                found[b] = (a, round(jac, 3), "same_packet_ocr")
    # a copy of a copy points at the file that is kept
    out = []
    for c, (k, sim, rule) in found.items():
        seen = {c}
        while k in found and k not in seen:
            seen.add(k)
            k = found[k][0]
        out.append((c, k, sim, rule))
    return sorted(out)


# a line said by someone in a court reporter's transcript: 'MADAM CLERK:', 'COMMISSIONER TUCCI:', 'MR. EVANS:'
_SPOKEN = re.compile(r"(?:COMMISSIONERS?|MAYOR|CLERK|SPEAKER|MR|MS|MRS)\.?\s*[A-Z'\- ]{0,22}[:;]")
_MIN_REPEAT = 6             # pages in a row; the same resolutions are read aloud at every reorganization meeting
_MIN_SPOKEN = 5             # of them with people speaking: a packet of signed forms can be filed with two meetings


def _runs(text: str, n: int = 6) -> set[int]:
    words = _WORD.findall(text.lower())
    return {hash(tuple(words[i:i + n])) for i in range(max(0, len(words) - n + 1))}


def find_repeated_pages(conn: sqlite3.Connection) -> list[tuple[str, int, str, int, float]]:
    """Pages of one meeting's transcript that are an earlier meeting's transcript again: (file, page, the earlier file,
    its page, share of the words). Six pages or more in a row, in the same order, with people speaking on five."""
    files = conn.execute(
        "SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'minutes' AND doc_format = 'transcript' "
        "AND meeting_date IS NOT NULL AND source_file NOT IN (SELECT source_file FROM document_copies) "
        "ORDER BY meeting_date, source_file").fetchall()
    day = {r[0]: r[1] for r in files}
    spoken: dict[tuple[str, int], set[int]] = {}
    index: dict[int, list[tuple[str, int]]] = defaultdict(list)
    for src in day:
        for page, text in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ?", (src,)):
            if len(_SPOKEN.findall(text)) >= 3 and len(runs := _runs(text)) >= 30:
                spoken[(src, page)] = runs
                for g in runs:
                    index[g].append((src, page))
    # pages most of whose words an earlier meeting's page has, by pair of files
    pairs: dict[tuple[str, str], list[tuple[int, int]]] = defaultdict(list)
    for (src, page), runs in spoken.items():
        hits: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        for g in runs:
            for f, q in index[g] if len(index[g]) <= 12 else ():       # words said at every meeting say nothing
                if day[f] < day[src]:
                    hits[f][q] += 1
        for f, on in hits.items():
            if sum(on.values()) >= 0.5 * len(runs):
                pairs[(src, f)].append((page, max(on, key=lambda q: on[q])))
    out: list[tuple[str, int, str, int, float]] = []
    for (src, f), found in pairs.items():
        if len(found) < _MIN_SPOKEN:
            continue
        shift = sorted(q - p for p, q in found)[len(found) // 2]       # how far apart the two files' pages are
        near = {p for p, q in found if abs(q - p - shift) <= 2}
        own = {n: _runs(t) for n, t in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ?", (src,))}
        theirs = {n: _runs(t) for n, t in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ?", (f,))}

        def share(p: int) -> float:
            beside = set().union(*(theirs.get(p + shift + k, set()) for k in (-2, -1, 0, 1, 2)))
            return len(own.get(p, set()) & beside) / max(1, len(own.get(p, set())))

        run: list[int] = []
        for p in [*(p for p in sorted(own) if share(p) >= 0.6), max(own) + 9]:
            if run and p - run[-1] <= 3:                                # a badly scanned page between two of them
                run += [n for n in range(run[-1] + 1, p + 1) if n in own]
                continue
            if len(run) >= _MIN_REPEAT and len(near & set(run)) >= _MIN_SPOKEN:
                out += [(src, n, f, max((n + shift + k for k in (0, -1, 1, -2, 2)),
                                        key=lambda q: len(own[n] & theirs.get(q, set()))), round(share(n), 2)) for n in run]
            run = [p]
    return sorted(out)


def pages_repeated(conn: sqlite3.Connection, src: str) -> set[int]:
    """The page numbers of a file that repeat another meeting's transcript (empty before the first run)."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'repeated_pages'").fetchone():
        return set()
    return {r[0] for r in conn.execute("SELECT page_number FROM repeated_pages WHERE source_file = ?", (src,))}


def mark_copies(conn: sqlite3.Connection, copies: list[tuple[str, str, float, str]]) -> dict[str, int]:
    """Record copies and remove their duplicate search chunks, agenda items and law citations."""
    from boc_rag import delete_chunks, init_fts  # chunk tables and the vector-store tombstones

    conn.executescript(SCHEMA)
    init_fts(conn)
    stats = {"copies": len(copies), "chunks_removed": 0, "agenda_items_removed": 0, "citations_removed": 0}
    has_citations = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'law_citations'").fetchone() is not None
    conn.execute("DELETE FROM document_copies")
    conn.executemany("INSERT INTO document_copies (source_file, same_as, similarity, rule) VALUES (?,?,?,?)",
                     copies)
    minutes = {r[0] for r in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'minutes'")}
    has_votes = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'votes'").fetchone() is not None
    stats["minutes_votes_removed"] = 0
    for src, *_ in copies:
        if has_votes and src in minutes:   # roll calls read from the second copy of the same minutes (Feb 2, 2010)
            stats["minutes_votes_removed"] += conn.execute(
                "DELETE FROM votes WHERE source_file = ? AND vote_basis <> 'certified_grid'", (src,)).rowcount
            conn.execute("DELETE FROM vote_exceptions WHERE source_file = ?", (src,))
            conn.execute("DELETE FROM spoken_votes WHERE source_file = ?", (src,))
        ids = delete_chunks(conn, src)
        conn.executemany("INSERT OR IGNORE INTO chunk_tombstones (chunk_id) VALUES (?)", [(i,) for i in ids])
        stats["chunks_removed"] += len(ids)
        stats["agenda_items_removed"] += conn.execute(
            "DELETE FROM agenda_items WHERE source_file = ?", (src,)).rowcount
        if has_citations:
            stats["citations_removed"] += conn.execute(
                "DELETE FROM law_citations WHERE source_file = ?", (src,)).rowcount
    return stats


def mark_repeated_pages(conn: sqlite3.Connection, found: list[tuple[str, int, str, int, float]]) -> tuple[int, list[str]]:
    """Record the pages that repeat another meeting's transcript: how many, and the files whose list changed."""
    conn.executescript(SCHEMA)
    before = {tuple(r) for r in conn.execute("SELECT source_file, page_number, same_as FROM repeated_pages")}
    conn.execute("DELETE FROM repeated_pages")
    conn.executemany("INSERT INTO repeated_pages (source_file, page_number, same_as, same_page, similarity) "
                     "VALUES (?,?,?,?,?)", found)
    return len(found), sorted({s for s, *_ in before ^ {(s, p, f) for s, p, f, *_ in found}})


def copy_files(conn: sqlite3.Connection) -> set[str]:
    """Files recorded as copies (empty before the first run)."""
    conn.executescript(SCHEMA)
    return {r[0] for r in conn.execute("SELECT source_file FROM document_copies")}


_CONFLICT_NOTE = "copies of one certified form disagree"


def dedupe_certified_votes(conn: sqlite3.Connection) -> dict[str, int]:
    """One certified reading per measure, date and member.

    When two files certify the same measure on the same date (the portal and archive copies of a packet,
    or a packet and the copy filed with the minutes), the reading kept comes from, in order: a packet
    rather than a minutes attachment, a file not recorded as a copy, the file that read more members,
    then name order. A member missing from that file keeps the other copy's reading. A member whose
    marks differ between copies is removed from the ledger and reported as a source_conflict."""
    conn.executescript(SCHEMA)
    copies = copy_files(conn)
    stats = {"measures": 0, "rows_removed": 0, "conflicts": 0}
    dates: set[str] = set()
    groups = conn.execute(
        "SELECT meeting_date, measure_id FROM votes WHERE vote_basis = 'certified_grid' "
        "GROUP BY meeting_date, measure_id HAVING COUNT(DISTINCT source_file) > 1").fetchall()
    for md, mid in groups:
        rows = conn.execute(
            "SELECT v.id, v.source_file, v.page_number, v.commissioner, v.vote, pf.document_type FROM votes v "
            "JOIN processed_files pf USING (source_file) WHERE v.vote_basis = 'certified_grid' "
            "AND v.measure_id = ? AND v.meeting_date IS ?", (mid, md)).fetchall()
        per_file: dict[str, dict[str, tuple[int, str, int]]] = defaultdict(dict)
        dtype: dict[str, str] = {}
        for rid, src, page, who, vote, doc_type in rows:
            per_file[src][who] = (rid, vote, page)
            dtype[src] = doc_type
        order = sorted(per_file, key=lambda f: (dtype[f] == "minutes", f in copies, -len(per_file[f]), f))
        stats["measures"] += 1
        drop: list[int] = []
        for who in sorted({w for marks in per_file.values() for w in marks}):
            readings = [(f, per_file[f][who]) for f in order if who in per_file[f]]
            if len({r[1][1] for r in readings}) > 1:
                drop += [r[1][0] for r in readings]
                f0, (_, _, page0) = readings[0]
                detail = "; ".join(f"{f}: {vote}" for f, (_, vote, _) in readings)
                if not conn.execute(   # the conflicting rows are gone after the first run; report it once
                        "SELECT 1 FROM vote_exceptions WHERE basis = 'certified_grid' AND reason = 'source_conflict'"
                        " AND measure_id = ? AND meeting_date IS ? AND commissioner = ? AND raw_text LIKE ?",
                        (mid, md, who, _CONFLICT_NOTE + "%")).fetchone():
                    conn.execute(
                        "INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner,"
                        " raw_text, reason, basis) VALUES (?,?,?,?,?,?, 'source_conflict', 'certified_grid')",
                        (f0, page0, md, mid, who, f"{_CONFLICT_NOTE}: {detail}"))
                stats["conflicts"] += 1
            else:
                drop += [r[1][0] for r in readings[1:]]
        if drop:
            conn.executemany("DELETE FROM votes WHERE id = ?", [(i,) for i in drop])
            stats["rows_removed"] += len(drop)
            if md:
                dates.add(md)
    stats["dates"] = sorted(dates)  # type: ignore[assignment]  # callers rebuild minutes votes for these
    return stats


def run(conn: sqlite3.Connection, rebuild_dates: bool = True) -> dict:
    """Mark copies, reconcile certified readings, and (by default) recompute minutes votes on the dates
    whose certified record changed, so transcript-vs-certified checks see one reading."""
    stats: dict = mark_copies(conn, find_copies(conn))
    stats["repeated_pages"], changed = mark_repeated_pages(conn, find_repeated_pages(conn))
    stats.update({f"votes_{k}": v for k, v in dedupe_certified_votes(conn).items()})
    conn.commit()
    if rebuild_dates:
        from boc_ingest import rebuild_minutes_votes, reindex_file  # late import: boc_ingest imports this module

        for src in changed:
            stats["votes_dates"] = sorted({*stats["votes_dates"], reindex_file(conn, src)})
        for d in stats["votes_dates"]:
            rebuild_minutes_votes(conn, dt.date.fromisoformat(d))
        conn.commit()
    stats["votes_dates"] = len(stats["votes_dates"])
    return stats


if __name__ == "__main__":
    from boc_db import connect

    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    c = connect()
    t0 = dt.datetime.now()
    print(run(c))
    for row in c.execute("SELECT rule, COUNT(*) FROM document_copies GROUP BY rule"):
        print(row)
    print("seconds", (dt.datetime.now() - t0).seconds)
