"""Phase 2 verification: sync_boc.py end to end, offline.

A local HTTP server stands in for the township portal. Checked:
- new documents are downloaded and ingested exactly once (SHA-256 in processed_files);
- identical bytes posted under a second URL are stored once (status 'duplicate');
- a second sync with nothing new downloads and ingests nothing and adds no rows;
- a file replaced at the same URL is detected, the old version's rows are retired, the new
  version is ingested, and the other URL that still serves the old bytes is kept;
- the schedule runs every Wednesday morning (after Tuesday meetings), with a second weekly run so the
  cached knowledge base never goes 7 days unused;
- a change to the parsing code makes the next sync derive the stored rows again, once.
"""

from __future__ import annotations

import datetime as dt
import functools
import http.server
import os
import re
import shutil
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
MEETING = dt.date(2026, 10, 6)
FILES = {  # url path -> (fixture, type, title)
    "agenda.pdf": ("BOC_Agenda_10-6-26.pdf", "agenda", "BOC Agenda - 10-6-26"),
    "resolutions.pdf": ("BOC_Resolutions_10-6-26.pdf", "resolution", "BOC Resolutions - 10-6-26"),
    "ord3626.pdf": ("BOC_Ord_3626_Intro.pdf", "ordinance", "BOC Ord 3626 - Intro"),
    "agenda-copy.pdf": ("BOC_Agenda_10-6-26.pdf", "agenda", "BOC Agenda - 10-6-26 (posted twice)"),
}


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep test output clean
        pass


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    site = tmp_path_factory.mktemp("site")
    for path, (fixture, _, _) in FILES.items():
        shutil.copy(FIX / fixture, site / path)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    data = tmp_path_factory.mktemp("kb")
    saved = dict(os.environ)
    os.environ.update({"BOC_DATA_DIR": str(data), "BOC_SQLITE_PATH": str(data / "boc.sqlite3"),
                       "BOC_CHROMA_DIR": str(data / "chroma"), "BOC_PDF_DIR": str(data / "pdfs"),
                       "BOC_LESSONS_PATH": str(data / "lessons.json")})
    os.environ.pop("GOOGLE_API_KEY", None)
    from boc_config import get_settings
    get_settings.cache_clear()
    yield site, base
    srv.shutdown()
    os.environ.clear()
    os.environ.update(saved)
    get_settings.cache_clear()


def _discover(base):
    from boc_models import DocumentType
    from boc_scrape import DocRef, MeetingRef

    def discover(_sess):
        docs = [DocRef(f"{base}/{path}", "portal", MEETING, "9001", "Board of Commissioners Meeting",
                       DocumentType(dtype), title) for path, (_, dtype, title) in FILES.items()]
        return ([MeetingRef("portal:9001", "portal", MEETING, "Board of Commissioners Meeting", False, "", len(docs))],
                docs, [])
    return discover


def _sync(base):
    import sync_boc
    return sync_boc.sync(evaluate=False, law=False, workers=2, refresh_days=36500, discover=_discover(base))


def _q(sql, *params):
    from boc_db import connect
    conn = connect()
    try:
        return [tuple(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _no_duplicate_rows():
    assert _q("SELECT sha256 FROM processed_files GROUP BY sha256 HAVING COUNT(*) > 1") == []
    assert _q("SELECT source_file FROM processed_files GROUP BY source_file HAVING COUNT(*) > 1") == []
    assert _q("SELECT meeting_date, measure_id, commissioner, roll_call_seq, source_file FROM votes "
              "GROUP BY 1, 2, 3, 4, 5 HAVING COUNT(*) > 1") == []


def test_first_sync_downloads_dedupes_and_ingests(env):
    _, base = env
    rep = _sync(base)
    assert rep["new_doc_urls"] == 4
    assert rep["download"] == {"downloaded": 3, "duplicate": 1, "failed": 0, "not_pdf": 0}
    assert rep["ingest"]["documents"] == 3 and rep["ingest"]["failed"] == 0
    assert _q("SELECT COUNT(*) FROM processed_files")[0][0] == 3
    dup = _q("SELECT r.local_file = o.local_file FROM remote_documents r JOIN remote_documents o "
             "ON o.url LIKE '%/agenda.pdf' WHERE r.url LIKE '%/agenda-copy.pdf' AND r.status = 'duplicate'")
    assert dup == [(1,)]  # the second URL points at the one stored copy
    assert _q("SELECT COUNT(*) FROM votes WHERE meeting_date = '2026-10-06' "
              "AND measure_match = 'certified_record'")[0][0] == 75
    _no_duplicate_rows()


def test_second_sync_is_a_no_op(env):
    _, base = env
    before = _q("SELECT (SELECT COUNT(*) FROM votes), (SELECT COUNT(*) FROM pages), (SELECT COUNT(*) FROM chunks)")
    rep = _sync(base)
    assert rep["new_doc_urls"] == 0
    assert rep["download"] == {"downloaded": 0, "duplicate": 0, "failed": 0, "not_pdf": 0}
    assert rep["replaced_files"] == [] and rep["requeued_missing"] == 0
    assert rep["ingest"]["documents"] == 0
    after = _q("SELECT (SELECT COUNT(*) FROM votes), (SELECT COUNT(*) FROM pages), (SELECT COUNT(*) FROM chunks)")
    assert before == after
    _no_duplicate_rows()


def test_file_replaced_at_same_url_is_reingested_and_old_rows_retired(env):
    site, base = env
    old_file = _q("SELECT local_file FROM remote_documents WHERE url LIKE '%/agenda.pdf'")[0][0]
    shutil.copy(FIX / "BOC_Agenda_10-20-26.pdf", site / "agenda.pdf")  # township re-posts a different file
    rep = _sync(base)
    assert [c["url"].rsplit("/", 1)[1] for c in rep["replaced_files"]] == ["agenda.pdf"]
    new_file = _q("SELECT local_file FROM remote_documents WHERE url LIKE '%/agenda.pdf'")[0][0]
    assert new_file != old_file
    assert _q("SELECT COUNT(*) FROM pages WHERE source_file = ?", old_file)[0][0] == 0      # retired
    assert _q("SELECT COUNT(*) FROM agenda_items WHERE source_file = ?", new_file)[0][0] == 18  # 10-20 agenda
    versions = _q("SELECT superseded FROM document_versions WHERE url LIKE '%/agenda.pdf' ORDER BY superseded")
    assert versions == [(0,), (1,)]
    # the copy URL still serves the old agenda: it is fetched and ingested on its own
    assert _q("SELECT status FROM remote_documents WHERE url LIKE '%/agenda-copy.pdf'") == [("downloaded",)]
    assert _q("SELECT COUNT(*) FROM processed_files")[0][0] == 4
    _no_duplicate_rows()


def test_weekly_schedule_runs_wednesday_morning():
    yml = (ROOT / ".github" / "workflows" / "sync_boc.yml").read_text()
    crons = re.findall(r'cron:\s*"(\S+) (\S+) (\S+) (\S+) (\S+)"', yml)
    assert crons, "no cron schedule"
    minute, hour, dom, month, dow = crons[0]
    assert (dom, month, dow) == ("*", "*", "3")          # every Wednesday
    assert 9 <= int(hour) <= 15                          # morning in New Jersey (UTC-4/-5)
    # a second weekly run keeps the cached knowledge base in use: GitHub deletes a cache unused for 7 days
    days = sorted(int(c[4]) for c in crons)
    assert len(days) >= 2 and max((b - a) % 7 or 7 for a, b in zip(days, days[1:] + days[:1])) < 7
    assert "python sync_boc.py" in yml and "GOOGLE_API_KEY: ${{ secrets.GOOGLE_API_KEY }}" in yml


def test_sync_derives_again_only_when_the_parsing_code_changes(env, monkeypatch):
    _, base = env
    import boc_ingest
    from boc_db import connect
    conn = connect()
    try:   # the first sync found no fingerprint, derived everything again and recorded it
        assert boc_ingest.stored_fingerprint(conn) == boc_ingest.derive_fingerprint()
    finally:
        conn.close()
    before = _q("SELECT (SELECT COUNT(*) FROM votes), (SELECT COUNT(*) FROM agenda_items), (SELECT COUNT(*) FROM chunks)")
    assert "rederived" not in _sync(base)                                     # same code: nothing derived again
    monkeypatch.setattr(boc_ingest, "derive_fingerprint", lambda: "0" * 64)   # as if a parser had changed
    rep = _sync(base)
    assert rep["rederived"]["citation_files"] >= 1
    assert _q("SELECT (SELECT COUNT(*) FROM votes), (SELECT COUNT(*) FROM agenda_items), "
              "(SELECT COUNT(*) FROM chunks)") == before                       # same text, same rows, no duplicates
    _no_duplicate_rows()
    assert "rederived" not in _sync(base)                                     # recorded: not repeated
