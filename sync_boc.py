"""Weekly auto-sync: discover -> download -> ingest -> embed -> evaluate.

Designed to run every Wednesday morning, after the Board's Tuesday meetings, and again on Saturday
(see .github/workflows/sync_boc.yml or the cron line in README.md).

Steps
1. Discover documents on the portal for every year the Township lists, and the 2008-2020 archive
   (``BOC_SYNC_ALL_YEARS``, default true). ``--full`` is kept as an alias for that full scan.
2. Download new URLs (SHA-256 de-duplicated; identical bytes are stored once).
3. Re-check files from recent meetings: the Township sometimes replaces a file at the
   same URL (e.g. an uncertified "Adopt" PDF later re-posted with the signed vote grid).
   A changed file is re-ingested and the old version's derived rows are retired.
4. Ingest everything not yet in ``processed_files``.
5. If the parsing code changed since the stored rows were derived (its fingerprint is kept in
   ``kb_meta``), derive votes, agenda items, citations and chunks again from the stored page text.
6. Refresh New Jersey law from the Legislature's bulk files (skipped when unchanged; changed
   sections are logged in ``law_changes``) and re-tier statutes the Board's documents cite.
7. Embed new chunks into Chroma (only when GOOGLE_API_KEY is set).
8. Run the evaluation suite and write a JSON report to data/sync_reports/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import sqlite3
import subprocess
import sys
from pathlib import Path

from boc_config import get_settings
from boc_db import connect
from boc_scrape import (_get, _session, discover_archive, discover_finance, discover_portal, download_pending,
                        init_scrape_schema, local_name, record_discovery)

log = logging.getLogger("sync_boc")

VERSIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS document_versions (
    url         TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    local_file  TEXT NOT NULL,
    fetched_at  TEXT NOT NULL DEFAULT (datetime('now')),
    superseded  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (url, sha256)
);
"""

DERIVED_TABLES = ("pages", "votes", "vote_exceptions", "agenda_items", "law_citations", "ordinance_headers")


def retire_source(conn: sqlite3.Connection, source_file: str) -> None:
    """Remove every row derived from an outdated file so a replacement never double-counts."""
    for t in DERIVED_TABLES:
        try:
            conn.execute(f"DELETE FROM {t} WHERE source_file = ?", (source_file,))
        except sqlite3.OperationalError:
            pass  # table not created yet
    try:
        from boc_rag import delete_chunks, init_fts

        init_fts(conn)
        conn.executemany("INSERT OR IGNORE INTO chunk_tombstones (chunk_id) VALUES (?)",
                         [(i,) for i in delete_chunks(conn, source_file)])   # and from the vector store later
    except sqlite3.OperationalError:
        pass
    conn.execute("DELETE FROM processed_files WHERE source_file = ?", (source_file,))


def refresh_recent(conn: sqlite3.Connection, days: int | None = None) -> list[dict]:
    """Re-fetch downloaded documents and pick up files replaced at the same URL. ``days`` 0 (the default)
    re-checks every downloaded file; a positive value limits the check to meetings in that many days."""
    conn.executescript(VERSIONS_SCHEMA)
    days = get_settings().refresh_days if days is None else days
    sess = _session()
    changed = []
    if days:
        since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
        rows = conn.execute("SELECT url, meeting_date, doc_type, title, sha256, local_file FROM remote_documents "
                            "WHERE status = 'downloaded' AND (meeting_date >= ? OR meeting_date IS NULL)",
                            (since,)).fetchall()
    else:
        rows = conn.execute("SELECT url, meeting_date, doc_type, title, sha256, local_file FROM remote_documents "
                            "WHERE status = 'downloaded'").fetchall()
    for url, mdate, dtype, title, old_sha, old_file in rows:
        try:
            r = _get(sess, url)
            if r.status_code != 200 or not r.content.startswith(b"%PDF"):
                continue
        except Exception as e:
            log.warning("refresh failed for %s: %s", url, e)
            continue
        sha = hashlib.sha256(r.content).hexdigest()
        if sha == old_sha:
            continue
        new_file = local_name(mdate, dtype, title, url + "#" + sha[:8])
        (Path(get_settings().pdf_dir) / new_file).write_bytes(r.content)
        conn.execute("INSERT OR IGNORE INTO document_versions (url, sha256, local_file, superseded) VALUES (?,?,?,1)",
                     (url, old_sha, old_file))
        conn.execute("INSERT OR IGNORE INTO document_versions (url, sha256, local_file) VALUES (?,?,?)",
                     (url, sha, new_file))
        retire_source(conn, old_file)
        conn.execute("UPDATE remote_documents SET sha256 = ?, local_file = ?, fetched_at = datetime('now') WHERE url = ?",
                     (sha, new_file, url))
        # Other URLs that served the same old bytes were stored as duplicates of old_file. They
        # may still serve the old version, so queue them to be fetched and ingested on their own.
        conn.execute("UPDATE remote_documents SET status = 'pending', sha256 = NULL, local_file = NULL "
                     "WHERE status = 'duplicate' AND local_file = ?", (old_file,))
        conn.commit()
        changed.append({"url": url, "meeting_date": mdate, "title": title, "old": old_file, "new": new_file})
    return changed


def requeue_missing(conn: sqlite3.Connection) -> int:
    """A file downloaded but not yet ingested may be missing when only the database persists
    between runs (the GitHub Actions cache keeps SQLite, not PDFs): fetch it again."""
    pdf_dir = Path(get_settings().pdf_dir)
    rows = conn.execute("SELECT url, local_file FROM remote_documents WHERE status = 'downloaded' "
                        "AND sha256 NOT IN (SELECT sha256 FROM processed_files)").fetchall()
    missing = [(url,) for url, f in rows if not f or not (pdf_dir / f).exists()]
    conn.executemany("UPDATE remote_documents SET status = 'pending' WHERE url = ?", missing)
    conn.commit()
    return len(missing)


def run_eval() -> dict:
    """Run eval_boc.py; its JSON summary is the last line of stdout."""
    proc = subprocess.run([sys.executable, "eval_boc.py", "--json"], capture_output=True, text=True,
                          cwd=Path(__file__).parent)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"error": "eval did not produce a summary", "stderr": proc.stderr[-2000:], "returncode": proc.returncode}


def sync(full: bool = False, refresh_days: int | None = None, workers: int = 3, evaluate: bool = True,
         law: bool = True, discover=None) -> dict:
    """One sync pass. ``discover(sess) -> (meetings, docs, media)`` replaces portal discovery
    (used by the offline tests); by default the live portal and the archive are scanned."""
    from boc_ingest import ingest_all
    from boc_rag import embed_pending
    from boc_statutes import ingest_law, mark_relevance

    conn = connect()
    init_scrape_schema(conn)
    sess = _session()
    report: dict = {"started": dt.datetime.now().isoformat(timespec="seconds"), "full": full}
    if discover is not None:
        report["new_doc_urls"] = record_discovery(conn, *discover(sess))
    elif full or get_settings().sync_all_years:
        pm, pd, pmed = discover_portal(sess)
        am, ad, amed = discover_archive(sess)
        report["new_doc_urls"] = record_discovery(conn, pm + am, pd + ad + discover_finance(sess), pmed + amed)
    else:
        today = dt.date.today()
        pm, pd, pmed = discover_portal(sess, start=dt.date(today.year - 1, 1, 1), end=dt.date(today.year, 12, 31))
        report["new_doc_urls"] = record_discovery(conn, pm, pd + discover_finance(sess), pmed)
    # Replacements first: re-queued duplicates are then fetched by the same download pass.
    report["replaced_files"] = refresh_recent(conn, refresh_days)
    report["requeued_missing"] = requeue_missing(conn)
    report["download"] = download_pending(conn)
    packets_before = {r[0] for r in conn.execute(
        "SELECT source_file FROM processed_files WHERE document_type = 'resolution'")}
    report["ingest"] = ingest_all(workers=workers)
    # A packet's form numbers that needed OCR repairs are confirmed against its meeting's agenda and minutes,
    # which may have been read in this same run after the packet was: read a new packet's unfiled grids again.
    unfiled = sorted({r[0] for r in conn.execute(
        "SELECT source_file FROM vote_exceptions WHERE reason = 'grid_unassigned' AND source_file IN "
        "(SELECT source_file FROM processed_files WHERE document_type = 'resolution')")} - packets_before)
    if unfiled:
        from boc_ingest import regrid
        report["regrid_new_packets"] = regrid(conn, files=unfiled)
    from boc_ingest import (derive_fingerprint, rebuild_minutes_votes, redate_certified_resolutions, rederive,
                            stored_fingerprint)
    if stored_fingerprint(conn) != derive_fingerprint():
        # The parsers changed since the stored rows were derived (or this database predates the fingerprint):
        # derive them again from the stored page text, so old and new meetings are read by the same code.
        report["rederived"] = rederive(conn, chunks=True)
    else:
        # a new packet may carry an earlier meeting's forms: date them, then re-read both meetings' minutes votes
        touched = sorted(redate_certified_resolutions(conn))
        for day in touched:
            rebuild_minutes_votes(conn, dt.date.fromisoformat(day))
        conn.commit()
        report["resolution_dates_redated"] = touched
    if law:
        try:
            report["law"] = ingest_law(conn, download=True)
        except Exception as e:  # the Legislature's server being down must not stop the sync
            log.warning("law refresh failed: %s", e)
            report["law"] = {"error": str(e)[:300], "relevance": mark_relevance(conn)}
        try:                                              # the State's rules and ethics opinions (boc_rules.py)
            from boc_rules import sync as sync_rules
            report["state_rules"] = sync_rules(conn)
        except Exception as e:  # the Division's site being down must not stop the sync
            log.warning("state rules refresh failed: %s", e)
            report["state_rules"] = {"error": str(e)[:300]}
    else:
        report["law"] = {"relevance": mark_relevance(conn)} if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'law_sections'").fetchone() else "skipped"
    if discover is None:                                  # the Township's news releases (boc_news.py), live runs only
        try:
            from boc_news import sync as sync_news
            s = get_settings()
            report["news"] = sync_news(conn, all_pages=True if s.news_all_pages else None)
        except Exception as e:  # the news pages being down must not stop the sync
            log.warning("news refresh failed: %s", e)
            report["news"] = {"error": str(e)[:300]}
    else:
        report["news"] = "skipped (offline discovery)"
    if discover is None:                                  # the Planning Board's records (boc_planning.py), live runs only
        try:
            from boc_planning import sync as sync_planning
            report["planning_board"] = sync_planning(conn)
        except Exception as e:  # the Planning Board calendar being down must not stop the sync
            log.warning("planning board refresh failed: %s", e)
            report["planning_board"] = {"error": str(e)[:300]}
    else:
        report["planning_board"] = "skipped (offline discovery)"
    if discover is None:                                  # the other boards' records (boc_boards.py), live runs only
        try:
            from boc_boards import sync as sync_boards
            report["other_boards"] = sync_boards(conn)
        except Exception as e:  # a board's calendar being down must not stop the sync
            log.warning("other boards refresh failed: %s", e)
            report["other_boards"] = {"error": str(e)[:300]}
    else:
        report["other_boards"] = "skipped (offline discovery)"
    if discover is None:                                  # the Township website's pages and notices (boc_site.py)
        try:
            from boc_site import sync as sync_site
            report["township_site"] = sync_site(conn)
        except Exception as e:  # the website being down must not stop the sync
            log.warning("township site refresh failed: %s", e)
            report["township_site"] = {"error": str(e)[:300]}
    else:
        report["township_site"] = "skipped (offline discovery)"
    if discover is None:
        try:
            from boc_elections import CONTEST, SCHEMA as ELECTIONS_SCHEMA, SOURCES, fetch, store
            conn.executescript(ELECTIONS_SCHEMA)
            stored = 0
            for year, kind, url in SOURCES:
                try:
                    c, sha, src = fetch(year, kind, url)
                    stored += store(conn, c, sha, src)
                except Exception as e:
                    log.warning("election %s: not read (%s)", url, e)
            report["elections"] = {"candidates": stored, "contest": CONTEST}
        except Exception as e:
            log.warning("election refresh failed: %s", e)
            report["elections"] = {"error": str(e)[:300]}
    else:
        report["elections"] = "skipped (offline discovery)"
    from boc_notices import rebuild as rebuild_notices
    report["legal_notices"] = rebuild_notices(conn)       # after the notices and the minutes are in: votes only they print
    from boc_words import rebuild as rebuild_words
    report["vote_words"] = rebuild_words(conn)            # the words at each abstention and each vote against
    from boc_members import sync_member_tables
    report["member_rows"] = sync_member_tables(conn)      # membership/office timelines (code-defined, quoted)
    from boc_finance import rebuild as rebuild_audits
    report["audits"] = rebuild_audits(conn)               # auditor's recommendations + officials in office
    try:                                                  # change orders, yearly lists over 20 percent, bid outcomes
        from boc_contracts import rebuild as rebuild_contracts
        report["contracts"] = rebuild_contracts(conn)
    except Exception as e:  # a page no longer reading like its hand-read reference row must not stop the sync
        log.warning("change-order tables not rebuilt: %s", e)
        report["contracts"] = {"error": str(e)[:300]}
    try:                                                  # sales of property, services and licences; business owners
        from boc_business import rebuild as rebuild_business
        report["business"] = rebuild_business(conn)
    except Exception as e:
        log.warning("sales and owners not rebuilt: %s", e)
        report["business"] = {"error": str(e)[:300]}
    try:                                                  # land-use boards' votes, appointments, recurring names
        from boc_connections import rebuild as rebuild_connections
        from boc_landuse import rebuild as rebuild_landuse
        report["land_use"] = rebuild_landuse(conn)
        report["connections"] = rebuild_connections(conn)
    except Exception as e:
        log.warning("connections not rebuilt: %s", e)
        report["connections"] = {"error": str(e)[:300]}
    try:                                                  # businesses, the people behind them, everyone by name
        from boc_ownership import rebuild as rebuild_ownership
        report["ownership"] = rebuild_ownership(conn)
    except Exception as e:
        log.warning("ownership not rebuilt: %s", e)
        report["ownership"] = {"error": str(e)[:300]}
    conn.commit()
    # Re-chunking a file deletes and re-inserts its keyword-index rows; merging the index's segments keeps it
    # (and the cached database) from growing with every run: one full re-derive tripled it, 60 MB -> 190 MB.
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'chunks_fts'").fetchone():
        conn.execute("INSERT INTO chunks_fts (chunks_fts) VALUES ('optimize')")
        conn.commit()
    try:                                                  # meeting recordings -> timestamped transcripts
        from boc_media import sync_media
        report["media"] = sync_media(conn)
    except Exception as e:  # a recording host being down must not stop the sync
        log.warning("media transcription failed: %s", e)
        report["media"] = {"error": str(e)[:300]}
    report["embedded_chunks"] = embed_pending()
    report["upcoming_meetings"] = [dict(zip(("date", "title"), r)) for r in conn.execute(
        "SELECT meeting_date, title FROM meetings WHERE meeting_date >= date('now') ORDER BY meeting_date LIMIT 4")]
    if evaluate:
        report["eval"] = run_eval()
    report["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    out = Path(get_settings().data_dir) / "sync_reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"sync_{dt.date.today().isoformat()}.json").write_text(json.dumps(report, indent=2, default=str))
    return report


def adopt_snapshot_vectors() -> dict[str, int]:
    """After the workflow swaps the cached database for a newer committed snapshot (seed/), keep the vectors the
    earlier runs embedded: mark their chunks as embedded, and drop vectors whose chunk the snapshot does not have,
    so search never cites text that is no longer in the database. The free embedding quota is small (a few
    hundred chunks a run), so none of it is spent twice."""
    s = get_settings()
    if not Path(s.chroma_dir).exists():
        return {"kept": 0, "removed": 0}
    import chromadb
    try:
        col = chromadb.PersistentClient(path=str(s.chroma_dir)).get_collection(s.collection_name)
    except Exception as e:   # no collection yet
        log.warning("no vector collection to keep: %s", e)
        return {"kept": 0, "removed": 0}
    ids: list[str] = []
    while True:
        got = col.get(include=[], limit=5000, offset=len(ids))["ids"]
        if not got:
            break
        ids += got
    conn = connect()
    have = {r[0] for r in conn.execute("SELECT chunk_id FROM chunks")}
    keep = [i for i in ids if i in have]
    stale = [i for i in ids if i not in have]
    for k in range(0, len(stale), 500):
        col.delete(ids=stale[k:k + 500])
    conn.executemany("UPDATE chunks SET embedded = 1 WHERE chunk_id = ?", [(i,) for i in keep])
    conn.commit()
    return {"kept": len(keep), "removed": len(stale)}


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="re-scan every year and the 2008-2020 archive")
    ap.add_argument("--refresh-days", type=int, default=None,
                    help="re-check files replaced at the same URL; default from BOC_REFRESH_DAYS (0 = every file)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--no-eval", action="store_true")
    ap.add_argument("--no-law", action="store_true", help="skip the weekly statute refresh")
    ap.add_argument("--adopt-snapshot", action="store_true",
                    help="after replacing data/boc.sqlite3 with seed/, keep the vectors already embedded, then exit")
    a = ap.parse_args()
    if a.adopt_snapshot:
        print(json.dumps(adopt_snapshot_vectors()))
        sys.exit(0)
    rep = sync(a.full, a.refresh_days, a.workers, not a.no_eval, law=not a.no_law)
    print(json.dumps({k: rep[k] for k in ("new_doc_urls", "download", "replaced_files", "ingest", "rederived", "law",
                                          "eval")
                      if k in rep}, default=str))
    ev = rep.get("eval") or {}
    if ev.get("total"):
        back = ev.get("fell_back_to_evidence_mode") or []
        print(f"eval: {ev['passed']}/{ev['total']} passed; " + (
            f"{ev.get('model_written', 0)} written by the model, {len(back)} fell back to evidence mode"
            if ev.get("llm") else "evidence mode (no GOOGLE_API_KEY)"))
        if back:   # shown on the run's summary page: a pass in evidence mode is not a pass of the model's answer
            print(f"::warning::{len(back)} eval answers fell back to evidence mode because a Gemini call failed "
                  f"(usually the free tier's rate limit): {', '.join(back)}")
    sys.exit(1 if ev.get("failed") else 0)
