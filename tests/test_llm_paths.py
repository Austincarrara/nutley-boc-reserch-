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


# ---- fixes from the first scheduled run with a Gemini key (2026-12-13: 16/20) ----

def test_questions_with_sql_templates_keep_both_tools_whatever_the_model_routes() -> None:
    """The model sent the 2024 tax-levy and 2025 audit questions to the documents alone and missed the exact rows."""
    for q in ("How much did Nutley's 2024 adopted budget raise by taxation for municipal purposes?",
              "What did the auditor recommend in the Township's 2025 audit?",
              "Did Antonelli Kantor Rivera contribute to any commissioner's campaign?"):
        assert boc_agent.heuristic_route(q) == Route.BOTH
        assert boc_agent.combine_routes(boc_agent.heuristic_route(q), Route.RAG_DOCS) == Route.BOTH
    assert boc_agent.combine_routes(Route.RAG_DOCS, Route.SQL_VOTES) == Route.SQL_VOTES


def test_quote_differing_only_in_letter_case_shows_the_pages_own_text(monkeypatch) -> None:
    from boc_models import Citation
    page = "MAYOR KELLY: Now the second piece, this is Ordinance Number 3575, ordinance of the Board of Commissioners"
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: page if p == 23 else "")
    ok, note, fixed = boc_agent.verify_citation(Citation(source_file="m.pdf", page_number=23,
                                                         quote="ORDINANCE NUMBER 3575, ordinance of the board"))
    assert ok and "page's own text" in note and fixed.quote == "Ordinance Number 3575, ordinance of the Board"
    ok, note, _ = boc_agent.verify_citation(Citation(source_file="m.pdf", page_number=23, quote="ORDINANCE NO. 3575"))
    assert not ok and "not found verbatim" in note     # different words are still refused


def test_quote_restoring_a_letter_the_scan_dropped_shows_the_pages_own_text(monkeypatch) -> None:
    """2026-12-20 run: the model quoted the 2013-02-05 p.77 vote grid as 'Record of Vote ...'; the scan prints
    'Record f Vote ...'. The page's own span is shown; changed letters, changed digits and short quotes are not."""
    from boc_models import Citation
    page = ("foregoing is a tr co y of a resolution adopted\nRecord f Vote Commissioner Commissioner Commissioner "
            "Commissioner Mayor\nRogers Tucci Evans Scarpelli Petracco\nYes X X\nthe Board did not adopt it in the "
            "amount of $6,981.60 for block 8602")
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: page if p == 77 else "")
    ok, note, fixed = boc_agent.verify_citation(Citation(
        source_file="m.pdf", page_number=77,
        quote="Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor\nRogers"))
    assert ok and "dropped" in note
    assert fixed.quote == "Record f Vote Commissioner Commissioner Commissioner Commissioner Mayor Rogers"
    for wrong in ("the Board did now adopt it",          # a changed letter makes another word: refused
                  "the Board did note adopt it",         # 'not' is too short to have lost a letter
                  "in the amount of $6,981.50 for block 8602",   # digits must be identical
                  "Record of Vote"):                     # under four words: never repaired
        ok, note, _ = boc_agent.verify_citation(Citation(source_file="m.pdf", page_number=77, quote=wrong))
        assert not ok, wrong


def test_a_quote_not_on_its_page_is_answered_with_what_the_page_prints(monkeypatch) -> None:
    """2026-12-20 run: the model left 'of docks' out of Commissioner Scarpelli's words (2012-11-20 p.12) and was only
    told the quote was not found, so its retry could not repair it. The failure now carries the page's closest
    words; a vote grid's failure says to cite the ledger instead."""
    from boc_models import Citation
    page = ("MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Going to vote yes on the\nissue of docks and "
            "I don't think the current table of\norganization is efficient.")
    grid = "Record f Vote Commissioner Commissioner Commissioner Commissioner Mayor\nRogers Tucci Evans Scarpelli Petracco\nYes X X\nX\nNo\n"
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: {12: page, 77: grid}.get(p, ""))
    ok, note, _ = boc_agent.verify_citation(Citation(
        source_file="m.pdf", page_number=12,
        quote="COMMISSIONER SCARPELLI: Going to vote yes on the\nissue and I don't think the current table"))
    assert not ok and "closest words on the page" in note and "issue of docks and I don't think" in note
    ok, note, _ = boc_agent.verify_citation(Citation(source_file="m.pdf", page_number=77,
                                                     quote="Record f Vote Commissioner Mayor Rogers No X X"))
    assert not ok and "Record of Vote grid" in note and "vote ledger" in note
    ok, note, _ = boc_agent.verify_citation(Citation(source_file="m.pdf", page_number=12,
                                                     quote="the township engineer reported on the paving schedule"))
    assert not ok and "closest words" not in note        # nothing alike on the page: no hint


def test_answer_resting_on_the_outside_record_always_says_so() -> None:
    from boc_models import Citation
    outside = Claim(statement="gift", citations=[Citation(source_file="outside_All_Nutley_BoC_ELEC_Contributions.xlsx",
                                                          page_number=301, quote="ANTONELLI KANTOR RIVERA")])
    by_sql = Claim(statement="gift", sql_evidence="SELECT amount FROM campaign_contributions WHERE row_number = 301")
    votes = Claim(statement="vote", sql_evidence="SELECT vote FROM votes WHERE measure_id = 'ORD 3575'")
    assert boc_agent.uses_outside_record([outside]) and boc_agent.uses_outside_record([votes, by_sql])
    assert not boc_agent.uses_outside_record([votes])


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_model_sees_the_pages_its_sql_rows_cite_and_labels_outside_records(monkeypatch) -> None:
    from boc_models import DraftAnswer
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-key-for-test")
    monkeypatch.setattr(boc_rag, "vector_store", lambda: None)
    monkeypatch.setattr(boc_agent, "save_lesson", lambda *a, **k: None)
    seen: dict[str, str] = {}

    def fake(model_cls, system, user):
        if model_cls is boc_agent.RouteDecision:
            return boc_agent.RouteDecision(route=Route.SQL_VOTES)
        if model_cls is boc_agent.SqlPlan:
            return boc_agent.SqlPlan(queries=[])
        if model_cls is DraftAnswer:
            seen["evidence"] = user
            return DraftAnswer(answer="Yes: two gifts to Commissioner Petracco's 2024 campaign.", claims=[
                Claim(statement="gifts", sql_evidence="SELECT contributor, amount FROM campaign_contributions "
                                                      "WHERE contributor LIKE '%ANTONELLI KANTOR RIVERA%'")])
        return boc_agent.AuditResult(passed=True)

    monkeypatch.setattr(boc_agent, "_structured", fake)
    r = boc_agent.answer("Did Antonelli Kantor Rivera contribute to any commissioner's campaign?")
    assert r.route == Route.BOTH                        # the model's SQL_VOTES did not drop the documents
    assert "outside record" in r.answer.lower() and not r.citation_failures
    r = boc_agent.answer("How did Commissioner Tucci vote on the adoption of Ordinance 3575?")
    assert "COMMISSIONER TUCCI: Abstain." in seen["evidence"]   # the roll-call page itself is in the evidence


def test_queries_are_shown_and_checked_with_their_values() -> None:
    """The model copied template queries into its claims without their values (2026-12-13, Nov 5 ordinances)."""
    sql = "SELECT * FROM votes WHERE meeting_date = ? AND note LIKE '%?%' AND n = ?"
    assert boc_agent.inline_params(sql, ("2026-11-05", 3)) == (
        "SELECT * FROM votes WHERE meeting_date = '2026-11-05' AND note LIKE '%?%' AND n = 3")
    assert boc_agent.inline_params("SELECT 1 WHERE a = ?", ("O'Toole",)) == "SELECT 1 WHERE a = 'O''Toole'"
    assert boc_agent.inline_params("SELECT 1 WHERE a = ? AND b = ?", ("x",)) == "SELECT 1 WHERE a = ? AND b = ?"


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_claim_citing_a_template_query_by_its_placeholders_is_verified_with_its_values() -> None:
    sql = "SELECT source_file, page_count FROM processed_files WHERE meeting_date = ?"
    results = boc_agent.run_sql([(sql, ("2026-11-05",))])
    claims, failures = boc_agent.verify_claims([Claim(statement="files", sql_evidence=sql)], results)
    assert not failures and claims[0].sql_evidence.endswith("meeting_date = '2026-11-05'")


def test_pages_cited_by_the_most_targeted_query_come_first(monkeypatch) -> None:
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: f"text of {f} p.{p}")
    broad = {"sql": "q1", "params": [], "error": None,
             "rows": [{"source_file": f"old{i}.pdf", "page_number": i} for i in range(1, 17)]}
    narrow = {"sql": "q2", "params": [], "error": None,
              "rows": [{"source_file": "2025-07-01_minutes.pdf", "page_number": 129}]}
    pages = boc_agent.row_pages([broad, narrow], have=[])
    assert [(d["source_file"], d["page_number"]) for d in pages][:2] == [("2025-07-01_minutes.pdf", 129),
                                                                         ("old1.pdf", 1)]
    assert len(pages) == 4 and pages[0]["text"].startswith("[[p.129]]")


def test_copying_slips_that_change_no_word_are_accepted_and_others_refused(monkeypatch) -> None:
    """2026-10-20 RES 284-26 p.15: a quote ended with a period where the page goes on, or with a scan's
    '6- 01-402-299' closed up, is the same words; a different amount is not."""
    from boc_models import Citation
    page = ("WHEREAS, the anticipated term of this contract is November 1, 2026, through October 31, 2027, at a "
            "total cost of $87,000.00, with $14,500.00 allocated to accounts 6-01-302-299, 6- 01-402-299, and")
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: page if p == 15 else "")
    def check(q: str):
        return boc_agent.verify_citation(Citation(source_file="r.pdf", page_number=15, quote=q))
    ok, _, fixed = check("through October 31, 2027, at a total cost of $87,000.00.")
    assert ok and fixed.quote.endswith("$87,000.00")
    assert check("allocated to accounts 6-01-302-299, 6-01-402-299, and")[0]
    assert not check("through October 31, 2027, at a total cost of $97,000.00.")[0]
    assert not check("at a total cost of $87,000.00 per year")[0]


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_marked_yes_question_gets_the_measures_the_member_missed() -> None:
    q = "Did a commissioner ask the clerk to mark him yes on resolutions he missed while out of the room?"
    first = boc_agent.run_sql(boc_agent.absent_vote_sql(q)[:1])[0]
    assert {(r["meeting_date"], r["measure"], r["commissioner"]) for r in first["rows"]} >= {
        ("2025-07-01", "RES 167-25", "SCARPELLI"), ("2025-07-01", "RES 168-25", "SCARPELLI")}


def test_adopting_a_snapshot_keeps_embedded_vectors_and_drops_orphans(monkeypatch, tmp_path) -> None:
    import chromadb
    import sync_boc
    col = chromadb.PersistentClient(path=str(tmp_path / "chroma")).get_or_create_collection("kb_test")
    col.add(ids=["c1", "c2", "gone"], embeddings=[[0.1, 0.2], [0.2, 0.1], [0.3, 0.3]])
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE chunks (chunk_id TEXT PRIMARY KEY, embedded INTEGER NOT NULL DEFAULT 0)")
    db.executemany("INSERT INTO chunks (chunk_id) VALUES (?)", [("c1",), ("c2",), ("new",)])
    monkeypatch.setattr(sync_boc, "get_settings",
                        lambda: SimpleNamespace(chroma_dir=tmp_path / "chroma", collection_name="kb_test"))
    monkeypatch.setattr(sync_boc, "connect", lambda: db)
    assert sync_boc.adopt_snapshot_vectors() == {"kept": 2, "removed": 1}
    assert dict(db.execute("SELECT chunk_id, embedded FROM chunks")) == {"c1": 1, "c2": 1, "new": 0}
    assert sorted(col.get(include=[])["ids"]) == ["c1", "c2"]


def test_a_page_cited_by_a_row_is_shown_with_what_the_row_records(monkeypatch) -> None:
    """The model found 'mark me yes on the resolutions I missed' but never named them: only the rows did."""
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: "COMMISSIONER SCARPELLI: He stepped out for a second.")
    rows = [{"meeting_date": "2025-07-01", "measure": "RES 167-25", "commissioner": "SCARPELLI",
             "transcript_vs_signed_form": "transcript=ABSENT certified=AYE", "source_file": "m.pdf", "page_number": 127}]
    pages = boc_agent.row_pages([{"sql": "q", "params": [], "error": None, "rows": rows}], have=[])
    header = boc_agent._evidence_block(pages, []).splitlines()[0]
    assert "measure=RES 167-25" in header and "transcript=ABSENT certified=AYE" in header


def test_a_draft_must_name_every_measure_a_targeted_query_returned() -> None:
    """Dec 16 and Dec 19, 2026: the model quoted 'mark me yes on the resolutions I missed' but named neither
    resolution (RES 167-25, RES 168-25), and its own audit passed the draft."""
    from boc_models import DraftAnswer
    sql = boc_agent.must_name("SELECT meeting_date, measure_id AS measure FROM vote_exceptions  WHERE x = 1", "measure")
    rows = [{"meeting_date": "2025-07-01", "measure": "RES 167-25"}, {"meeting_date": "2025-07-01", "measure": "RES 168-25"}]
    targeted = {"sql": " ".join(sql.split()), "params": [], "error": None, "rows": rows}  # matched by its words
    other = {"sql": "SELECT 'RES 999-25' AS measure", "params": [], "error": None,
             "rows": [{"measure": "RES 999-25"}]}                                         # not registered: ignored
    draft = DraftAnswer(answer="He asked the clerk to mark him yes on the resolutions he missed.")
    assert boc_agent.uncovered(draft, [targeted, other]) == ["RES 167-25 (2025-07-01)", "RES 168-25 (2025-07-01)"]
    named = DraftAnswer(answer="Resolution 167-25 and RES 168\u201125 (July 1, 2025).")      # a typographic hyphen
    assert boc_agent.uncovered(named, [targeted]) == []
    in_claim = DraftAnswer(answer="Yes.", claims=[Claim(statement="RES 167-25, RES 168-25", sql_evidence="SELECT 1")])
    assert boc_agent.uncovered(in_claim, [targeted]) == []
    near = DraftAnswer(answer="Resolutions 1167-25 and 167-251; also 168-25.")
    assert boc_agent.uncovered(near, [targeted]) == ["RES 167-25 (2025-07-01)"]


def test_the_page_before_a_roll_call_is_shown_when_the_measure_is_moved_there(monkeypatch) -> None:
    pages = {126: "COMMISSIONER PETRACCO: Yes, this is\nResolution 167-25. ... I move the resolution.",
             127: "MADAM CLERK: Commissioner Scarpelli.\nCOMMISSIONER PETRACCO: Thank you. He\nstepped out for a second.",
             128: "I move the resolution.\nMADAM CLERK: Commissioner Scarpelli.\nCommissioner Petracco.",
             40: "Resolution 12-25 ... MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye."}
    monkeypatch.setattr(boc_agent, "get_page_text", lambda f, p: pages.get(p, ""))
    rows = [{"meeting_date": "2025-07-01", "measure": "RES 167-25", "source_file": "m.pdf", "page_number": 127},
            {"meeting_date": "2025-07-01", "measure": "RES 168-25", "source_file": "m.pdf", "page_number": 128},
            {"meeting_date": "2025-01-07", "measure": "RES 12-25", "source_file": "m.pdf", "page_number": 40}]
    out = boc_agent.row_pages([{"sql": "q", "params": [], "error": None, "rows": rows}], have=[])
    assert [(d["page_number"], d["page_end"]) for d in out] == [(126, 127), (128, 128), (40, 40)]
    assert out[0]["text"].startswith("[[p.126]]\nCOMMISSIONER PETRACCO: Yes, this is\nResolution 167-25.")
    assert "[[p.127]]\nMADAM CLERK: Commissioner Scarpelli." in out[0]["text"]
    assert "[[p.127]]" not in out[1]["text"]      # p.127 is already in the evidence: it is not shown twice


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_a_draft_that_leaves_out_the_missed_measures_is_retried_and_told_which(monkeypatch) -> None:
    from boc_models import DraftAnswer
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-key-for-test")
    monkeypatch.setattr(boc_rag, "vector_store", lambda: None)
    lessons: list[str] = []
    monkeypatch.setattr(boc_agent, "save_lesson", lambda lesson, q, *a, **k: lessons.append(lesson))
    prompts: list[str] = []
    request = ("COMMISSIONER SCARPELLI: Aye.\nAnd, Madam Clerk, can you mark me yes on the\nresolutions I missed, "
               "please? Thank you.")

    def fake(model_cls, system, user):
        if model_cls is boc_agent.RouteDecision:
            return boc_agent.RouteDecision(route=Route.BOTH)
        if model_cls is boc_agent.SqlPlan:
            return boc_agent.SqlPlan(queries=[])
        if model_cls is DraftAnswer:
            prompts.append(user)
            cite = boc_agent.Citation(source_file="2025-07-01_minutes_BOC_Minutes_-_7-1-25_07e255.pdf",
                                      page_number=129, quote=request)
            text = "Yes. On July 1, 2025 Commissioner Scarpelli asked to be marked yes on the resolutions he missed."
            claims = [Claim(statement="the request", citations=[cite])]
            if len(prompts) > 1:                     # the retry names them, citing the query written for this
                text += " The signed forms record him voting yes on RES 167-25 and RES 168-25."
                claims.append(Claim(statement="RES 167-25 and RES 168-25", sql_evidence=(
                    "SELECT measure_id FROM vote_exceptions WHERE reason = 'source_conflict' AND "
                    "meeting_date = '2025-07-01' AND commissioner = 'SCARPELLI'")))
            return DraftAnswer(answer=text, claims=claims)
        return boc_agent.AuditResult(passed=True)    # the model's own audit passed the first draft, as on GitHub

    monkeypatch.setattr(boc_agent, "_structured", fake)
    r = boc_agent.answer("Did a commissioner ask the clerk to mark him yes on resolutions he missed while out of the room?")
    assert r.attempts == 2 and not r.citation_failures and "RES 167-25" in r.answer
    assert "does not name RES 167-25 (2025-07-01)" in prompts[1] and "RES 168-25 (2025-07-01)" in prompts[1]
    assert "[[p.126]]" in prompts[0] and "Resolution 167-25." in prompts[0]   # the page the measure is moved on
    assert lessons and "name every one of them" in lessons[0]


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_an_answer_from_one_record_says_when_the_other_disagrees() -> None:
    """Dec 23, 2026: the model answered AYE for Scarpelli on RES 141-22 from the signed form; the minutes print 'I'll abstain'."""
    sql = ("SELECT meeting_date, measure_id, commissioner, vote FROM votes WHERE meeting_date = '2022-05-17' "
           "AND measure_id = 'RES 141-22' AND commissioner = '{}'")
    note = boc_agent.conflict_note([Claim(statement="x", sql_evidence=sql.format("SCARPELLI"))])
    assert "the minutes have ABSTAIN; the signed form has AYE" in note and "p.6" in note
    assert boc_agent.conflict_note([Claim(statement="x", sql_evidence=sql.format("KELLY"))]) == ""


@pytest.mark.skipif(not DB.exists(), reason="needs the knowledge base")
def test_every_ordinance_introduced_that_day_must_be_named() -> None:
    from boc_models import DraftAnswer
    rows = boc_agent.run_sql(boc_agent.meeting_sql("What ordinances were introduced at the November 5, 2026 meeting?"))
    draft = DraftAnswer(answer="Ordinance No. 3627 and Ordinance No. 3628.", claims=[])
    assert boc_agent.uncovered(draft, rows) == ["3629 (2026-11-05)"]
