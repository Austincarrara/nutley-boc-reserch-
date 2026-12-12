"""The code paths that run only with a Gemini key, exercised without one (no network).

* Every Gemini step falls back to the deterministic path when the API fails (a free-tier rate limit must
  degrade an answer to evidence mode, never crash the eval or the weekly sync).
* An answer written by the model shows the result rows of each SQL claim, not only the query text.
* The embedding pass is budgeted, marks each batch as it lands, backs off on a rate limit and never raises.
"""
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

import boc_agent
import boc_rag
from boc_models import AgentResponse, Claim, Route

DB = Path(__file__).resolve().parent.parent / "data" / "boc.sqlite3"


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_gemini_failures_fall_back_to_evidence_mode(monkeypatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-key-for-test")
    monkeypatch.setattr(boc_rag, "vector_store", lambda: None)      # no embedding calls

    def broken(*_a, **_k):
        raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")

    monkeypatch.setattr(boc_agent, "_structured", broken)            # route, SQL, answer and audit all fail
    monkeypatch.setattr(boc_agent, "save_lesson", lambda *a, **k: None)
    r = boc_agent.answer("When was Ordinance 3626 adopted?")
    text = boc_agent.format_response(r)
    assert r.claims and not r.citation_failures
    assert "2026-10-20" in text or "October 20, 2026" in text
    assert text.startswith("EVIDENCE MODE")


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_model_written_answer_shows_sql_result_rows() -> None:
    r = AgentResponse(question="q", route=Route.SQL_VOTES, answer="Ordinance 3626 was adopted on 2026-10-20.",
                      claims=[Claim(statement="adoption", sql_evidence="SELECT 'ORD 3626' AS measure, 3 AS n")],
                      insufficient_evidence=False)
    text = boc_agent.format_response(r)
    assert "SQL: SELECT 'ORD 3626'" in text
    assert 'result (1 row(s)): [{"measure": "ORD 3626", "n": 3}]' in text


class _FakeStore:
    def __init__(self, fail_first: int = 0, always: bool = False) -> None:
        self.added: list[str] = []
        self.fail_first, self.always = fail_first, always

    def delete(self, ids: list[str]) -> None:
        pass

    def add(self, chunks, batch: int = 64) -> int:
        if self.always or self.fail_first:
            self.fail_first = max(0, self.fail_first - 1)
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
        self.added += [c.chunk_id for c in chunks]
        return len(chunks)


def _chunk_db(n: int) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("CREATE TABLE chunks (chunk_id TEXT, text TEXT, source_file TEXT, page_number INT, page_end INT,"
                       " meeting_date TEXT, document_type TEXT, section TEXT, measure_id TEXT, embedded INT);"
                       "CREATE TABLE chunk_tombstones (chunk_id TEXT);")
    conn.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?,?,0)",
                     [(f"c{i:03d}", f"text {i}", "f.pdf", 1, 1, "2026-01-01",
                       "law" if i % 2 else "minutes", "", "") for i in range(n)])
    return conn


def _wire(monkeypatch, conn, store, per_run: int = 4000) -> None:
    class _Keep:  # embed_pending closes its connection; keep the in-memory one open for the asserts
        def __getattr__(self, k):
            return getattr(conn, k)

        def close(self) -> None:
            pass

    monkeypatch.setattr(boc_rag, "vector_store", lambda: store)
    monkeypatch.setattr(boc_rag, "connect", lambda: _Keep())
    monkeypatch.setattr(boc_rag, "init_fts", lambda c: None)
    monkeypatch.setattr(boc_rag, "get_settings", lambda: SimpleNamespace(embed_max_per_run=per_run, embed_minutes=60))
    monkeypatch.setattr(boc_rag.time, "sleep", lambda s: None)


def test_embedding_is_budgeted_and_township_records_come_first(monkeypatch) -> None:
    conn, store = _chunk_db(10), _FakeStore()
    _wire(monkeypatch, conn, store, per_run=4)
    assert boc_rag.embed_pending(batch=2) == 4
    kinds = {r["chunk_id"]: r["document_type"] for r in conn.execute("SELECT chunk_id, document_type FROM chunks")}
    assert all(kinds[c] == "minutes" for c in store.added)          # statutes wait for the Township's records
    assert conn.execute("SELECT SUM(embedded) FROM chunks").fetchone()[0] == 4


def test_embedding_backs_off_on_rate_limit_then_stops_without_raising(monkeypatch) -> None:
    conn, store = _chunk_db(6), _FakeStore(fail_first=1)
    _wire(monkeypatch, conn, store)
    assert boc_rag.embed_pending(batch=3) == 6                     # one 429, a wait, then every batch lands
    conn2, stuck = _chunk_db(6), _FakeStore(always=True)
    _wire(monkeypatch, conn2, stuck)
    assert boc_rag.embed_pending(batch=3) == 0                     # persistent 429: stop, keep nothing marked
    assert conn2.execute("SELECT SUM(embedded) FROM chunks").fetchone()[0] == 0
