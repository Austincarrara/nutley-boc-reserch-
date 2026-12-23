"""Phase 1 verification: core pipeline on real Nutley PDFs (two meetings, Oct 6 and Oct 20, 2026).

Covers: SHA-256 de-duplication, per-page OCR fallback, agenda parsing, certified
Record-of-Vote grids (digital and scanned), transcript roll calls, exception handling
(no guessed votes), read-only SQL guardrails, citation verification, and the agent in
evidence mode (no API key needed).
"""

from __future__ import annotations

import datetime as dt
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures"

SAMPLES = [
    ("BOC_Agenda_10-6-26.pdf", "agenda", "2026-10-06", "BOC Agenda - 10-6-26"),
    ("BOC_Resolutions_10-6-26.pdf", "resolution", "2026-10-06", "BOC Resolutions - 10-6-26"),
    ("BOC_Ord_3626_Intro.pdf", "ordinance", "2026-10-06", "BOC Ord 3626 - Intro"),
    ("BOC_Minutes_10-6-26.pdf", "minutes", "2026-10-06", "BOC Minutes - 10-6-26"),
    ("BOC_Agenda_10-20-26.pdf", "agenda", "2026-10-20", "BOC Agenda - 10-20-26"),
    ("BOC_Resolutions_10-20-26.pdf", "resolution", "2026-10-20", "BOC Resolutions - 10-20-26"),
    ("BOC_Ord_3626_Adopt.pdf", "ordinance", "2026-10-20", "BOC Ord 3626 - Adopt"),
    ("BOC_Minutes_10-20-26.pdf", "minutes", "2026-10-20", "BOC Minutes - 10-20-26"),
]


@pytest.fixture(scope="session")
def db(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("boc")
    os.environ.update({
        "BOC_DATA_DIR": str(tmp), "BOC_SQLITE_PATH": str(tmp / "test.sqlite3"),
        "BOC_CHROMA_DIR": str(tmp / "chroma"), "BOC_PDF_DIR": str(FIX), "BOC_LESSONS_PATH": str(tmp / "lessons.json"),
    })
    os.environ.pop("GOOGLE_API_KEY", None)
    from boc_config import get_settings
    get_settings.cache_clear()
    import boc_rag
    boc_rag._VS = None
    from boc_db import connect
    from boc_ingest import _worker_init, analyze, persist
    from boc_models import DocumentMeta, DocumentType
    conn = connect()
    metas = {name: DocumentMeta(source_file=name, meeting_date=dt.date.fromisoformat(date),
                                document_type=DocumentType(dtype), title=title)
             for name, dtype, date, title in SAMPLES}
    # read in parallel and stored in order, as ingest_all does (one after another the OCR takes three minutes)
    with ProcessPoolExecutor(max_workers=4, initializer=_worker_init) as pool:
        read = {name: pool.submit(analyze, FIX / name, meta) for name, meta in metas.items()}
        stats = {name: persist(conn, read[name].result()) for name in metas}
    return conn, stats


def q(conn, sql, *params):
    return [tuple(r) for r in conn.execute(sql, params).fetchall()]


def test_every_sample_ingested(db):
    conn, stats = db
    assert all(stats[n] is not None for n, *_ in SAMPLES)
    assert q(conn, "SELECT COUNT(*) FROM processed_files")[0][0] == len(SAMPLES)


def test_sha256_dedup_never_reingests(db):
    conn, _ = db
    from boc_ingest import ingest_file
    from boc_models import DocumentMeta, DocumentType
    again = ingest_file(FIX / "BOC_Agenda_10-20-26.pdf",
                        DocumentMeta(source_file="copy.pdf", document_type=DocumentType.AGENDA), conn)
    assert again is None


def test_ocr_fallback_per_page(db):
    conn, _ = db
    # Oct 6 minutes: 40 scanned pages + 31 text pages; Oct 20 resolutions: fully scanned.
    assert q(conn, "SELECT ocr_pages FROM processed_files WHERE source_file='BOC_Minutes_10-6-26.pdf'")[0][0] == 40
    assert q(conn, "SELECT ocr_pages, page_count FROM processed_files WHERE source_file='BOC_Resolutions_10-20-26.pdf'")[0] == (24, 24)
    p3 = q(conn, "SELECT text FROM pages WHERE source_file='BOC_Minutes_10-6-26.pdf' AND page_number=3")[0][0]
    assert "Sunshine notice" in p3 and "Rizman" not in p3


def test_agenda_items(db):
    conn, _ = db
    ids = {r[0] for r in q(conn, "SELECT measure_id FROM agenda_items WHERE meeting_date='2026-10-20'")}
    assert len(ids) == 18
    assert {"ORD 3626", "RES 275-26", "RES 285-26", "RES 291-26"} <= ids


def test_certified_grids_digital_and_scanned(db):
    conn, _ = db
    for date, expected in (("2026-10-06", 15), ("2026-10-20", 18)):
        rows = q(conn, "SELECT measure_id, COUNT(*), SUM(vote='AYE') FROM votes WHERE measure_match='certified_record' "
                       "AND meeting_date=? GROUP BY measure_id", date)
        assert len(rows) == expected, (date, len(rows))
        assert all(n == 5 and ayes == 5 for _, n, ayes in rows)


def test_certification_date_typo_is_flagged_not_trusted(db):
    """RES 261-26's certification line says 'October 6, 2025' inside the Oct 6, 2026 packet.
    2025-10-06 was not a meeting, so the packet date is used and the conflict is logged."""
    conn, _ = db
    assert q(conn, "SELECT DISTINCT meeting_date FROM votes WHERE measure_id='RES 261-26'") == [("2026-10-06",)]
    exc = q(conn, "SELECT raw_text FROM vote_exceptions WHERE reason='certification_date_conflict' "
                  "AND measure_id='RES 261-26'")
    assert len(exc) == 1 and "October 6, 2025" in exc[0][0]


def test_reused_resolution_number_is_flagged_not_merged(db):
    conn, _ = db
    dates = {r[0] for r in q(conn, "SELECT DISTINCT meeting_date FROM votes WHERE measure_id='RES 270-26'")}
    assert dates == {"2026-10-06", "2026-10-20"}
    assert q(conn, "SELECT COUNT(*) FROM vote_exceptions WHERE reason='duplicate_measure_number'")[0][0] >= 1


def test_ordinance_votes_from_transcripts(db):
    conn, _ = db
    intro = q(conn, "SELECT vote FROM votes WHERE measure_id='ORD 3626' AND meeting_date='2026-10-06'")
    adopt = q(conn, "SELECT vote, action FROM votes WHERE measure_id='ORD 3626' AND meeting_date='2026-10-20'")
    assert [r[0] for r in intro] == ["AYE"] * 5
    assert len(adopt) == 5 and all(r == ("AYE", "adoption") for r in adopt)
    assert q(conn, "SELECT COUNT(*) FROM votes WHERE measure_id='HEARING ORD 3626'")[0][0] == 5


def test_one_vote_per_member_per_measure_per_meeting(db):
    conn, _ = db
    dups = q(conn, "SELECT meeting_date, measure_id, commissioner, COUNT(*) c FROM votes "
                   "GROUP BY 1,2,3 HAVING c > 1")
    assert dups == []


def test_unclear_responses_are_exceptions_not_votes(db):
    conn, _ = db
    # Oct 20 bills: transcript attributes Scarpelli's and Petracco's replies to Tucci.
    mism = q(conn, "SELECT commissioner FROM vote_exceptions WHERE reason='speaker_mismatch' AND measure_id='BILLS' "
                   "AND meeting_date='2026-10-20'")
    assert {r[0] for r in mism} == {"SCARPELLI", "PETRACCO"}
    assert q(conn, "SELECT COUNT(*) FROM votes WHERE measure_id='BILLS' AND meeting_date='2026-10-20'")[0][0] == 3
    # No NAY exists in these two meetings; a parser bug once produced one from "(no response recorded)".
    assert q(conn, "SELECT COUNT(*) FROM votes WHERE vote='NAY'")[0][0] == 0
    assert q(conn, "SELECT COUNT(*) FROM votes WHERE vote NOT IN ('AYE','NAY','ABSTAIN','ABSENT')")[0][0] == 0


def test_exec_session_not_double_counted(db):
    conn, _ = db
    assert q(conn, "SELECT COUNT(*) FROM votes WHERE measure_id='EXEC SESSION'")[0][0] == 0


@pytest.mark.parametrize("sql", [
    "DELETE FROM votes", "SELECT 1; DROP TABLE votes", "ATTACH DATABASE 'x.db' AS x",
    "PRAGMA writable_schema=1", "UPDATE votes SET vote='NAY'", "INSERT INTO votes DEFAULT VALUES",
    "CREATE TABLE t(x)", "WITH x AS (SELECT 1) DELETE FROM votes",
])
def test_readonly_rejects_writes(db, sql):
    from boc_db import ReadOnlyViolation, run_readonly_select
    with pytest.raises(ReadOnlyViolation):
        run_readonly_select(sql)


def test_readonly_allows_select(db):
    from boc_db import run_readonly_select
    rows = run_readonly_select("WITH v AS (SELECT * FROM votes) SELECT COUNT(*) AS n FROM v")
    assert rows[0]["n"] > 0


def test_citation_verification(db):
    from boc_agent import verify_citation
    from boc_models import Citation
    ok, _, _ = verify_citation(Citation(source_file="BOC_Minutes_10-20-26.pdf", page_number=13,
                                        quote="MAYOR KELLY: Aye."))
    assert ok
    bad, msg, _ = verify_citation(Citation(source_file="BOC_Minutes_10-20-26.pdf", page_number=13,
                                           quote="COMMISSIONER EVANS: Nay, I oppose this ordinance."))
    assert not bad and "not found" in msg
    # Right quote, wrong page by one: corrected to the true page, not rejected.
    conn, _ = db
    quote = "Ordinance Number 3626, an ordinance to amend Chapter 622"
    true_page = q(conn, "SELECT page_number FROM pages WHERE source_file='BOC_Minutes_10-20-26.pdf' "
                        "AND replace(text, char(10), ' ') LIKE ?", f"%{quote}%")[0][0]
    ok2, msg2, fixed = verify_citation(Citation(source_file="BOC_Minutes_10-20-26.pdf", page_number=true_page + 1,
                                                quote=quote))
    assert ok2 and fixed.page_number == true_page and "corrected" in msg2


def test_law_citations_extracted(db):
    conn, _ = db
    laws = {r[0] for r in q(conn, "SELECT DISTINCT normalized FROM law_citations")}
    assert "N.J.S.A. 40A:11-5" in laws and "N.J.S.A. 19:44A-20.5" in laws


def test_agent_votes_question_evidence_mode(db):
    from boc_agent import answer
    r = answer("How did each commissioner vote on Ordinance 3626?")
    assert r.route.value in ("SQL_VOTES", "BOTH")
    assert not r.insufficient_evidence and not r.citation_failures
    assert any(c.sql_evidence and "ORD 3626" in c.sql_evidence for c in r.claims)


def test_agent_docs_question_evidence_mode(db):
    from boc_agent import answer
    r = answer("What does the stormwater control ordinance amend?")
    assert not r.citation_failures
    assert any(c.citations for c in r.claims)


def test_agent_refuses_when_records_are_silent(db):
    from boc_agent import answer
    r = answer("What did the casino licensing ordinance of 1987 say about slot machines?")
    assert r.insufficient_evidence and not r.claims


# --- Absence parsing regressions found during the full-corpus run (no DB needed) -----------

def _pages(text):
    from boc_models import PageText
    return [PageText(page_number=1, text=text, ocr=False)]


def test_absence_full_names_and_suffixes():
    from boc_votes import cover_page_absences
    text = ("Commissioner Thomas J. Evans (absent/excused)\nMayor John V. Kelly, III\n"
            "Commissioner Scarpelli - Absent/Excused")
    assert cover_page_absences(_pages(text), {"EVANS", "KELLY", "SCARPELLI"}) == {"EVANS", "SCARPELLI"}


def test_absence_spoken_by_clerk_is_not_read_as_a_member_named_is():
    """2009-01-06: 'Commissioner Tucci is absent' once produced a member called 'IS'."""
    from boc_votes import cover_page_absences
    assert cover_page_absences(_pages("THE CLERK: Commissioner Tucci is\nabsent, excused at this time."),
                               {"TUCCI"}) == {"TUCCI"}


def test_absence_ocr_fragments_are_ignored_or_snapped_never_invented():
    """2012-08-07: a clipped margin turned 'Petracco' into 'etracco' (once a member 'ETRACCO')."""
    from boc_votes import cover_page_absences
    text = "Commissioner Absent\nMayor\netracco absent/excused\nMayor Petracoo -Absent/Excused"
    assert cover_page_absences(_pages(text), {"PETRACCO"}) == {"PETRACCO"}


def test_document_roster_uses_surnames_not_first_names():
    from boc_votes import document_roster
    text = "Commissioner Mauro Tucci\nCommissioner Tucci moved\nMayor Joanne Cocchiola\nMayor Cocchiola\nCOMMISSIONER EVANS: Aye."
    assert document_roster(_pages(text)) == {"TUCCI", "COCCHIOLA", "EVANS"}


# --- Extraction and roll-call regressions found in the 2008-2012 transcripts ----------------

def test_squeezed_stray_characters_are_removed():
    """A corrupted OCR layer slips letters between real ones ('Ayee.', '$2,a760'); a real glyph
    advances about its own width, a stray one is followed by the next glyph much sooner."""
    from boc_pdf import squeezed_chars
    def ch(t, x, w=9.3):
        return {"text": t, "x0": x, "x1": x + w, "top": 100.0, "upright": True}
    chars = [ch("A", 0), ch("y", 9.3), ch("e", 18.6), ch("e", 27.9), ch(".", 30.9, 2.5)]
    assert squeezed_chars(chars) == {(27.9, 100.0, "e")}
    clean = [ch(c, i * 9.3) for i, c in enumerate("Aye.")]
    assert squeezed_chars(clean) == set()


def test_digit_followed_by_an_overlapping_space_is_kept():
    """Annual Financial Statement forms pad figures with space characters that overlap the digits
    ('$ 1 30,907,768.69'); the digit before such a space is real and must not be dropped."""
    from boc_pdf import squeezed_chars
    row = [("1", 461.8, 5.5), (" ", 462.0, 2.7), ("3", 467.2, 5.5), ("0", 472.8, 5.5)]
    chars = [{"text": t, "x0": x, "x1": x + w, "top": 200.9, "upright": True} for t, x, w in row]
    # the digit stays; only the space drawn on top of it goes, so the figure reads 130 and not '1 30'
    assert squeezed_chars(chars) == {(462.0, 200.9, " ")}


def test_padding_space_dropped_but_word_spaces_kept():
    """Bill list 2023-07-18 p.2 draws a space at the same x as the '1' of 1,457.52; a real word space
    starts near the end of the glyph before it and leaves a gap."""
    from boc_pdf import squeezed_chars
    row = [("O", 470.0, 4.9), (" ", 483.46, 1.98), ("1", 485.52, 4.44), (" ", 485.52, 1.98), (",", 489.97, 2.19),
           ("4", 492.16, 4.44), ("d", 520.0, 4.6), (" ", 524.4, 2.6), ("w", 528.8, 6.0)]
    chars = [{"text": t, "x0": x, "x1": x + w, "top": 305.1, "upright": True} for t, x, w in row]
    assert squeezed_chars(chars) == {(485.52, 305.1, " ")}


def test_ocr_word_space_moved_before_the_word_it_starts():
    """Minutes 2011-08-16 p.43: the OCR layer writes 'o','f',' ','N','u' but places the space 0.06pt right of the
    'N', so sorting by position read 'ofN utley'. The space is moved, not dropped."""
    from boc_pdf import text_layer_fixes
    row = [("o", 258.96, 6.25), ("f", 265.35, 5.35), (" ", 270.85, 3.06), ("N", 270.79, 9.20), ("u", 279.88, 6.50)]
    chars = [{"text": t, "x0": x, "x1": x + w, "top": 40.67, "upright": True} for t, x, w in row]
    drop, move = text_layer_fixes(chars)
    assert drop == set()
    assert list(move) == [(270.85, 40.67, " ")]
    assert abs(move[(270.85, 40.67, " ")] - 270.78) < 1e-6  # just before the N


def test_transcript_page_detection_ignores_scan_specks():
    """Minutes 2014-05-06 p.80: 24 numbered lines and 24 specks from the scan's margin ('f', '~', 'I!')."""
    from boc_pdf import page_is_transcript
    numbered = "\n".join(f"{i} line of testimony number {i}" for i in range(1, 25))
    specks = "\n".join(["f", "t", "~", '"', "I!", "I", "I!", "I!", "~", "i", "I", "'", "!/", "~: ii", '"', "ii",
                        "Ii", "I!", "It", "Page 80", "Veritext/NJ Reporting Company", "800-227-8440", "{ 25 voice"])
    assert page_is_transcript(numbered + "\n" + specks)
    assert not page_is_transcript("WHEREAS, the Township\n" * 10)


def test_roll_call_lines_with_leftover_line_numbers_and_split_names():
    """Minutes 2011-05-17 p.12: a line number the clean-up left, and a surname the scan split in three."""
    from boc_models import PageText
    from boc_votes import normalize_speaker, to_turns
    text = ("MADAM CLERK: Mayor Cocchiola?\nMAYOR COCCH I OLA: Aye.\nMADAM CLERK: Commissioner Petracco?\n"
            "6 COMMISSIONER PETRACCO: Aye.\n4 I move the resolution.\n")
    turns = to_turns([PageText(page_number=12, text=text)])
    assert [(t.speaker, t.text) for t in turns] == [
        ("MADAM CLERK", "Mayor Cocchiola?"), ("MAYOR COCCHIOLA", "Aye."),
        ("MADAM CLERK", "Commissioner Petracco?"), ("COMMISSIONER PETRACCO", "Aye. 4 I move the resolution.")]
    assert normalize_speaker("MAYOR KELLY III") == "MAYOR KELLY"
    assert normalize_speaker("COMMISSIONER SCAR PELLI") == "COMMISSIONER SCARPELLI"


def test_tabled_resolution_number_names_no_vote():
    """Minutes 2012-07-03 p.17: 'And, Resolution 176-12 is going to be tabled tonight.' It was never voted on."""
    from boc_votes import _spoken_resolutions
    assert _spoken_resolutions("MAYOR PETRACCO: Aye. And, Resolution 176-12 is going to be tabled tonight.", "12") == []
    assert _spoken_resolutions("I move Resolution 176-12. Second.", "12") == ["RES 176-12"]


def test_second_call_of_a_member_who_answered_starts_the_next_roll_call():
    """Minutes 2011-02-15 pp.18-19: the reading of the next resolution ran into the Mayor's 'Aye', so two roll calls
    follow each other with no motion turn between them. A call repeated after no answer replaces the first."""
    from boc_models import PageText
    from boc_votes import parse_transcript_rollcalls
    one = ("MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye .\nMADAM CLERK: Commissioner Tucci?\n"
           "COMMISSIONER TUCCI: Aye .\nMADAM CLERK: Mayor Cocchiola?\n")
    text = (one + "MAYOR COCCHIOLA: Aye . MR SCARPELLI Whereas the Township ... I move the resolution .\n"
            + one + "MAYOR COCCHIOLA: Aye .\n")
    calls = parse_transcript_rollcalls([PageText(page_number=18, text=text)])
    assert [[e.name for e in rc.entries] for rc in calls] == [["SCARPELLI", "TUCCI", "COCCHIOLA"]] * 2
    again = ("MADAM CLERK: Commissioner Evans?\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
             "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=3, text=again)])
    assert [[(e.name, e.raw) for e in rc.entries] for rc in calls] == [[("EVANS", "Aye."), ("TUCCI", "Aye.")]]


def test_speaker_labels_the_scan_garbled():
    """'MR . SCARPELLI:' (a space before the period) and line numbers left before any label."""
    from boc_models import PageText
    from boc_votes import to_turns
    text = "MR . SCARPELLI: Whereas the Township\n6 UNIDENTIFIED COMMISSIONER: Second .\n0 MADAM CLERK: Commissioner Evans?"
    assert [(t.speaker, t.text) for t in to_turns([PageText(page_number=19, text=text)])] == [
        ("MR. SCARPELLI", "Whereas the Township"), ("UNIDENTIFIED COMMISSIONER", "Second ."),
        ("MADAM CLERK", "Commissioner Evans?")]


def test_attendance_reply_starting_here_is_present_even_if_absent_follows():
    """Minutes 2013-11-19 p.2: the clerk's 'All present, Mayor, with the exception of Commissioner Rogers who is absent'
    ran on into the Mayor's reply 'Here.'; the Mayor was present and voted all evening."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    text = ("MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Here.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: Here.\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Here. All present, Mayor, with "
            "the exception of Commissioner Rogers who is absent, excused this evening.\n"
            "MAYOR PETRACCO: I move to close the public portion.\nCOMMISSIONER TUCCI: Second.\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: Aye.\nMADAM CLERK: Mayor Petracco?\n(Inaudible)\n")
    led = build_transcript_votes("t.pdf", [PageText(page_number=2, text=text)], dt.date(2013, 11, 19), [])
    assert not [v for v in led.votes if v.commissioner == "PETRACCO" and v.vote.value == "ABSENT"]


def test_money_amounts_rejoined_only_when_well_formed():
    from boc_pdf import fix_money_spacing
    assert fix_money_spacing("Finance $2, 760, 719. 33,") == "Finance $2,760,719.33,"
    assert fix_money_spacing("Payroll $8 46, 936. 4 0") == "Payroll $846,936.40"
    assert fix_money_spacing("for $500 25 years") == "for $500 25 years"
    # an amount at the end of a line is rejoined without running on into the next line
    assert fix_money_spacing("was $ 1 30,907,768.69\n2. Amount") == "was $130,907,768.69\n2. Amount"
    assert fix_money_spacing("(*) $ 129,559,221.88\n3. Seventy") == "(*) $129,559,221.88\n3. Seventy"


def test_running_headers_and_footers_removed_from_minutes():
    from boc_pdf import strip_running_lines
    pages = [f"Township of Nutley Public Meeting 1/20/09\nMADAM CLERK: Commissioner Evans?\nline {i}\n"
             f"Florham Park, NJ -- Shrewsbury, NJ (973) 740-1100" for i in range(6)]
    out = strip_running_lines(pages)
    assert all("Florham Park" not in t and "Public Meeting 1/20/09" not in t for t in out)
    assert all("MADAM CLERK: Commissioner Evans?" in t for t in out)   # speaker turns are never stripped


def test_split_surname_in_speaker_label_is_rejoined():
    from boc_votes import normalize_speaker
    assert normalize_speaker("COMMISSIONER SCAR PELLI") == "COMMISSIONER SCARPELLI"
    assert normalize_speaker("MAYOR KELLY III") == "MAYOR KELLY"
    assert normalize_speaker("MADAM CLERK") == "MADAM CLERK"


@pytest.mark.parametrize("raw,expected", [
    ("Aye.", "AYE"), ("No.", "NAY"), ("Yes, and I'd like to say I enjoyed watching you", "AYE"),
    ("Deputy Chief, good luck in your retirement. Yes.", "AYE"), ("I'll vote Aye and I also want to thank you", "AYE"),
    ("I have concerns, so I vote no.", "NAY"), ("Abstain.", "ABSTAIN"), ("Here.", "ATTENDANCE"),
    ("(No audible response)", None),
    ("Before I vote, I must praise some people. Is this the last one? No.", None),   # never a guessed NAY
    ("No, I'm sorry -- aye.", None),
    ("Voting no.", "NAY"),       # Commissioner Rogers confirming his vote on Ordinance 3223, 2012-11-20 p.9
])
def test_vote_response_classification(raw, expected):
    from boc_votes import classify_response
    got = classify_response(raw)
    assert (got.value if hasattr(got, "value") else got) == expected


def test_resolution_citing_a_capital_ordinance_is_not_an_ordinance_vote():
    """2009-01-20: the Sirchie Tactical Truck resolution was once filed as 'ORD 3029' because its
    text says the funds are in 'Capital Ordinance 3029L'."""
    import datetime as dt
    from boc_votes import RollCall, identify_measures
    window = ('"Whereas, the funds are available in an appropriation entitled Capital Ordinance 3063C '
              "'Purchase of Emergency Service Unit-Tactical Vehicle' and in Capital Ordinance 3029L "
              "'Purchase of Police Tactical Equipment'; \"Now, therefore, be it resolved by the Board of "
              "Commissioners that a contract for one Tactical Truck be awarded to Sirchie Acquisition Company LLC.\" "
              "I move the resolution. COMMISSIONER SCARPELLI: Second.")
    rc = RollCall(seq=9, entries=[], window=window, window_page=22, page=23, attendance=False)
    (m,) = identify_measures(rc, [], set(), dt.date(2009, 1, 20))
    assert not m.measure_id.startswith("ORD") and "Sirchie" in m.summary


def test_spoken_ordinance_on_second_reading_is_still_an_ordinance_vote():
    import datetime as dt
    from boc_votes import RollCall, identify_measures
    window = "Ordinance No. 3626, an ordinance to establish stormwater control, on second reading. I move the ordinance."
    rc = RollCall(seq=5, entries=[], window=window, window_page=10, page=10, attendance=False)
    (m,) = identify_measures(rc, [], set(), dt.date(2026, 10, 20))
    assert m.measure_id == "ORD 3626" and m.action == "adoption"


def test_an_ordinance_introduction_closed_with_i_move_the_resolution_is_the_ordinance():
    """2017-03-13 p.5: Mayor Scarpelli introduced Ordinance 3352 with the ordinance formula and closed with 'I move
    the resolution.' The vote is the ordinance's introduction."""
    import datetime as dt
    from boc_votes import RollCall, identify_measures
    window = ("Seeing none, we'll go to ordinance introductions. This is ordinance number 3352, an ordinance to amend "
              "ordinance 412 of the Code of the Township of Nutley, entitled water and more specifically, Chapter 685, "
              "Article I, regulations and rates. Public hearing to be held what date, Madam Clerk?\nMADAM CLERK: It "
              "should be April 18th, 2017.\nMAYOR SCARPELLI: April 18th, 2017. I move that this ordinance be passed to "
              "a second reading advertised in The Nutley Sun, together with the notice required by law, and that further"
              " consideration of said ordinance for final passage by the Board of Commissioners to be held at a second "
              "reading on April 18th, 2017. I move the resolution.\nCOMMISSIONER TUCCI: I'll second that.")
    rc = RollCall(seq=3, entries=[], window=window, window_page=5, page=5, attendance=False)
    (m,) = identify_measures(rc, [], set(), dt.date(2017, 3, 13))
    assert m.measure_id == "ORD 3352" and m.action == "introduction"


def test_an_abstention_after_remarks_with_no_one_in_them_is_read():
    """2017-03-13 p.9: Commissioner Rogers on the PBA settlement (Resolution 69-17): 'No one knows the burden that you
    carry ... I would have to abstain. As that, I abstain.' The signed form records his abstention."""
    from boc_models import VoteValue
    from boc_votes import classify_response
    rogers = ("Before I cast my vote, I certainly second what your Commissioner said. No one knows the burden that you "
              "carry unless they walk in your shoes and wore that uniform. I have been advised by counsel, who has done "
              "extensive research on whether I can participate in this vote. I cannot. It would be a conflict of "
              "interest. I must abide by what counsel has advised me, so I cannot vote. And therefore, counsel, I would "
              "have to abstain. As that, I abstain.")
    assert classify_response(rogers) == VoteValue.ABSTAIN
    assert classify_response("Well, no. I abstain.") is None        # a 'no' that may be a vote: left for review


def test_hearing_close_is_not_a_second_vote_on_the_ordinance():
    """'Move to close.' after 'Anybody like to be heard on Ordinance Number 3519?' closes the hearing; only the
    following 'Move the ordinance.' roll call is the vote on the ordinance (2023-08-01 transcript, pp. 10-12)."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import AgendaItem, build_transcript_votes
    roll = ("THE CLERK: Commissioner Kelly.\nCOMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Evans.\n"
            "COMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Petracco.\nCOMMISSIONER PETRACCO: Aye.\n"
            "THE CLERK: Commissioner Tucci.\nCOMMISSIONER TUCCI: Aye.\nTHE CLERK: Mayor Scarpelli.\nMAYOR SCARPELLI: Aye.\n")
    text = ("MAYOR SCARPELLI: Ordinances. Commissioner Evans.\n"
            "COMMISSIONER EVANS: Ordinance Number 3519. This ordinance is for funding the improvements.\n"
            "MAYOR SCARPELLI: Anybody like to be heard on ordinance Number 3519? Seeing none.\n"
            "COMMISSIONER EVANS: Move to close.\nCOMMISSIONER TUCCI: Second.\n" + roll +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + roll +
            "COMMISSIONER EVANS: This is an ordinance to amend the zoning code. I move that this ordinance be "
            "passed to a second reading and advertised in the Nutley Sun. I move the ordinance.\n"
            "COMMISSIONER TUCCI: Second.\n" + roll)
    agenda = [AgendaItem("ORD 3519", "ordinance_adopt", "EVANS", "BOND ORDINANCE FOR SCHOOL IMPROVEMENTS", 1),
              AgendaItem("ORD 3521", "ordinance_intro", "EVANS", "AN ORDINANCE TO AMEND THE ZONING CODE OF THE TOWNSHIP", 1)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=1, text=text, ocr=False)], dt.date(2023, 8, 1), agenda)
    by_measure = {}
    for v in led.votes:
        by_measure.setdefault(v.measure_id, set()).add(v.roll_call_seq)
    assert set(by_measure) == {"HEARING ORD 3519", "ORD 3519", "ORD 3521"}
    assert all(len(seqs) == 1 for seqs in by_measure.values())


def test_bare_motion_after_hearing_close_is_the_ordinance_vote():
    """2025-01-07 transcript, pp. 23-34: after the hearing on Ordinance 3575 is closed, 'I'll move it.' is the
    vote on 3575 itself; 'Number 3576' read after 'one more ordinance' names the next ordinance."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import AgendaItem, build_transcript_votes
    roll = ("MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Tucci.\n"
            "COMMISSIONER TUCCI: Abstain.\nMADAM CLERK: Commissioner Scarpelli.\nCOMMISSIONER SCARPELLI: Aye.\n"
            "MADAM CLERK: Commissioner Petracco.\nCOMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Mayor Kelly.\nMAYOR KELLY: Aye.\n")
    text = ("MAYOR KELLY: Now the second piece, this is Ordinance Number 3575, authorizing the acquisition of "
            "property identified as Block 2304, Lots 18 and 17. I move to open the public hearing.\n"
            "COMMISSIONER EVANS: Move to close.\nMAYOR KELLY: I'll second.\n" + roll +
            "MAYOR KELLY: Do you want to move it or --\nCOMMISSIONER EVANS: I'll move it.\n"
            "COMMISSIONER PETRACCO: Second.\n" + roll +
            "MAYOR KELLY: I think we have one more ordinance on for this evening, Commissioner Evans?\n"
            "COMMISSIONER EVANS: Yes, Mayor. Number 3576. This is administrative.\n"
            "MAYOR KELLY: I move to open the public hearing.\nCOMMISSIONER EVANS: Move to close.\n"
            "COMMISSIONER TUCCI: Second.\n" + roll +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + roll)
    agenda = [AgendaItem("ORD 3575", "ordinance_adopt", "EVANS", "AUTHORIZING THE ACQUISITION OF PROPERTY", 1),
              AgendaItem("ORD 3576", "ordinance_adopt", "EVANS", "TRANSFER OF A FINANCIAL AGREEMENT", 1)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=1, text=text, ocr=False)], dt.date(2025, 1, 7), agenda)
    seqs = {}
    for v in led.votes:
        seqs.setdefault(v.measure_id, set()).add(v.roll_call_seq)
    assert set(seqs) == {"HEARING ORD 3575", "ORD 3575", "HEARING ORD 3576", "ORD 3576"}
    assert all(len(s) == 1 for s in seqs.values())
    assert {v.vote for v in led.votes if v.measure_id == "ORD 3575" and v.commissioner == "TUCCI"} == {"ABSTAIN"}


def test_licence_and_permit_numbers_are_not_resolution_numbers():
    from boc_votes import _spoken_resolutions
    raffle = ("COMMISSIONER SCARPELLI: Whereas, raffle license applications have been received from the following "
              "organization: Spring Garden School PTO, License Number 01-26, on-premises merchandise raffle")
    assert _spoken_resolutions(raffle, "26") == []
    assert _spoken_resolutions("PTO Radcliffe School, License number 06-15 for Tricky Tray; License No. 07-15", "15") == []
    assert _spoken_resolutions('St. Mary\'s Rosary Society, License No. 11-09, 12-09, March 27, 2009;', "09") == []
    assert _spoken_resolutions("Nutley Music Booster Association, License 14-12 and 15-12 for on-premise", "12") == []
    # a typed list: '<title> No. <resolution>/', the title ending in 'Bid'
    assert _spoken_resolutions('Reject All Bids Received for "Safe Routes to School" Bid No. 297-15/Authorize', "15") \
        == ["RES 297-15"]
    # misspoken, but a resolution: Nutley's ordinances have four-digit numbers
    assert _spoken_resolutions("I have Ordinance Number 208-20. I move as written.", "20") == ["RES 208-20"]
    assert _spoken_resolutions("Resolution No. 247-18 has been pulled, 248-18. Whereas,", "18") == ["RES 248-18"]
    assert _spoken_resolutions("I move Resolutions 281 and 282-26.", "26") == ["RES 281-26", "RES 282-26"]


def test_resolution_adopted_at_an_earlier_meeting_is_a_reference():
    """2015-09-15 transcript p.26: the resolution read rescinds Resolution 224-15, which the certified forms show
    adopted on 2015-08-04. Named in the reading, 224-15 is not the measure voted on."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    roll = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\nMADAM CLERK: Mayor Petracco?\n"
            "MAYOR PETRACCO: Aye.\n")
    text = ("COMMISSIONER EVANS: WHEREAS, Resolution 224-15 was adopted by the Board of Commissioners of the Township "
            "of Nutley at their meeting held on Tuesday, August 4th; NOW, THEREFORE, BE IT RESOLVED, by the Board of "
            "Commissioners of the Township of Nutley, that Resolution No. 224-15 be and is hereby rescinded. So move.\n"
            "COMMISSIONER TUCCI: Second.\n" + roll)
    pages = [PageText(page_number=26, text=text, ocr=False)]
    day = dt.date(2015, 9, 15)
    assert {v.measure_id for v in build_transcript_votes("t.pdf", pages, day, []).votes} == {"RES 224-15"}
    later = build_transcript_votes("t.pdf", pages, day, [], adopted_before=frozenset({"RES 224-15", "ORD 3300"}))
    assert {v.measure_id for v in later.votes} == {"UNIDENTIFIED 2015-09-15#1"}


def test_agenda_resolution_numbered_in_another_year_is_a_typo():
    import datetime as dt
    from boc_votes import AgendaItem, agenda_year_typos
    items = [AgendaItem("RES 8-24", "resolution", "EVANS", "Award of Professional Services contract", 3),
             AgendaItem("RES 10-25", "resolution", "EVANS", "Shared services", 3),
             AgendaItem("ORD 3602", "ordinance_adopt", "KELLY", "Bond ordinance", 4)]
    assert [a.measure_id for a in agenda_year_typos(items, dt.date(2025, 1, 7))] == ["RES 8-25", "RES 10-25", "ORD 3602"]
    both = [AgendaItem("RES 257-20", "resolution", "", "a", 1), AgendaItem("RES 257-21", "resolution", "", "b", 1)]
    assert [a.measure_id for a in agenda_year_typos(both, dt.date(2021, 10, 5))] == ["RES 257-20", "RES 257-21"]


def test_certified_resolution_dates_follow_the_forms_own_evidence():
    import sqlite3
    from boc_ingest import redate_certified_resolutions
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE processed_files (source_file TEXT PRIMARY KEY, meeting_date TEXT);
        CREATE TABLE votes (source_file TEXT, page_number INTEGER, meeting_date TEXT, measure_id TEXT,
                            commissioner TEXT, vote_basis TEXT);
        CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT);
        CREATE TABLE vote_exceptions (source_file TEXT, meeting_date TEXT, measure_id TEXT, reason TEXT, basis TEXT);
        CREATE TABLE agenda_items (meeting_date TEXT, measure_id TEXT);""")
    c.execute("INSERT INTO vote_exceptions VALUES ('r3-17-20.pdf', '2020-01-14', 'RES 71-20', 'clerk_note', 'certified_grid')")
    head = "BOARD OF COMMISSIONERS Resolution Introduced by: Mayor John V. Kelly, III Date: {} Seconded by: X No. {}"
    cases = [  # (file, packet, page, stored, measure, header date or None, agenda dates, expected)
        ("r2-4-25.pdf", "2025-02-04", 6, "2025-02-04", "RES 7-25", "January 7, 2025", ["2025-01-07"], "2025-01-07"),
        ("r2-4-25.pdf", "2025-02-04", 1, "2025-02-04", "RES 1-25", "January 7, 2025", [], "2025-02-04"),
        ("r2-4-25.pdf", "2025-02-04", 7, "2025-01-07", "RES 8-25", "January 7, 2025", ["2025-01-07"], "2025-01-07"),
        ("r3-17-20.pdf", "2020-03-17", 24, "2020-01-14", "RES 71-20", "March 17, 2020", ["2020-03-17"], "2020-03-17"),
        ("m3-4-14.pdf", "2014-03-04", 224, "2013-10-01", "RES 49-14", None, [], "2014-03-04"),
        ("r5-18-21.pdf", "2021-05-18", 6, "2021-05-04", "RES 124-21", None, ["2021-05-18"], "2021-05-18"),
        ("r4-17-18.pdf", "2018-04-17", 12, "2018-04-03", "RES 109-18", "April 3, 2018", ["2018-04-17"], "2018-04-03"),
        ("o12-18-18.pdf", "2018-12-18", 3, "2018-12-20", "ORD 3407", None, [], "2018-12-20"),
    ]
    for src, packet, page, stored, mid, hdr, agenda, _ in cases:
        c.execute("INSERT OR IGNORE INTO processed_files VALUES (?, ?)", (src, packet))
        c.execute("INSERT INTO votes VALUES (?, ?, ?, ?, 'EVANS', 'certified_grid')", (src, page, stored, mid))
        c.execute("INSERT INTO pages VALUES (?, ?, ?)", (src, page, head.format(hdr, mid) if hdr else "WHEREAS, ..."))
        c.executemany("INSERT INTO agenda_items VALUES (?, ?)", [(d, mid) for d in agenda])
    touched = redate_certified_resolutions(c)
    assert c.execute("SELECT meeting_date FROM vote_exceptions").fetchone() == ("2020-03-17",)      # 'Via Telephone'
    got = {(src, mid): d for src, mid, d in c.execute("SELECT source_file, measure_id, meeting_date FROM votes")}
    assert got == {(src, mid): want for src, _, _, _, mid, _, _, want in cases}
    assert touched == {"2025-02-04", "2025-01-07", "2020-01-14", "2020-03-17", "2013-10-01", "2014-03-04",
                       "2021-05-04", "2021-05-18"}


def test_explicit_procedural_motion_beats_agenda_content():
    """2024-03-05 pp.23-24: a resident's remarks on cancer screening, the bill list, 'Move the bills.' The roll call
    is the bills, not 'Recognize March as Multiple Myeloma Awareness Month'."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import AgendaItem, build_transcript_votes
    roll = ("MADAM CLERK: Commissioner Kelly?\nCOMMISSIONER KELLY: Aye.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\nMADAM CLERK: Mayor Scarpelli?\n"
            "MAYOR SCARPELLI: Aye.\n")
    text = ("MS. SMITH: March is the month to recognize this cancer; myeloma and colon cancer awareness matter, "
            "and screening is so important for multiple people in the township.\n"
            "MADAM CLERK: Thank you, Mayor. Bill list for March 5th, 2024. Public Affairs, $83,548.01.\n"
            "COMMISSIONER EVANS: Move the bills.\nCOMMISSIONER KELLY: Second.\n" + roll)
    agenda = [AgendaItem("RES 54-24", "resolution", "SCARPELLI", "Recognize March as Multiple Myeloma Awareness Month", 2)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=24, text=text, ocr=False)], dt.date(2024, 3, 5), agenda)
    assert {v.measure_id for v in led.votes} == {"BILLS"}


def test_executive_session_motion_is_not_the_item_announced_for_after_it():
    """2022-04-05 p.20: 'we do require an executive session this evening. Upon return from the executive session we
    will have our budget introduction ... I'll entertain that motion.' The roll call is the executive session, not
    Resolution 100-22 (2022 Municipal Budget Introduction); an agenda item for the closed session itself still matches."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import AgendaItem, build_transcript_votes
    roll = ("THE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Kelly?\n"
            "COMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
            "THE CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\nTHE CLERK: Mayor Tucci?\n"
            "MAYOR TUCCI: Aye.\n")
    text = ("MAYOR TUCCI: Before we get into our agenda, we do require an executive session this evening. Upon return "
            "from the executive session we will have our 2022 municipal budget introduction, along with entertaining "
            "both resolutions that are listed here. I'll entertain that motion.\nCOMMISSIONER EVANS: Second.\n" + roll)
    pages = [PageText(page_number=20, text=text, ocr=False)]
    budget = AgendaItem("RES 100-22", "resolution", "TUCCI", "2022 MUNICIPAL BUDGET INTRODUCTION", 2)
    led = build_transcript_votes("t.pdf", pages, dt.date(2022, 4, 5), [budget])
    assert {v.measure_id for v in led.votes} == {"EXEC SESSION"}
    closed = AgendaItem("RES 99-22", "resolution", "TUCCI", "Executive Session - Contract Negotiations", 2)
    led = build_transcript_votes("t.pdf", pages, dt.date(2022, 4, 5), [budget, closed])
    assert {v.measure_id for v in led.votes} == {"RES 99-22"}


def test_member_answer_without_a_colon_is_read():
    """2025-09-16 p.33: the reporter left out the colon after every one of the Mayor's answers ('MAYOR KELLY Aye.'),
    so Mayor Kelly's votes at that meeting were missing."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    text = ("DEPUTY MAYOR EVANS: ... that the Treasurer is hereby authorized to refund overpayments of tax charges in "
            "the amount of $5,719.18 for Block 5800, Lot 28. So move.\nCOMMISSIONER TUCCI: Second.\n"
            "THE CLERK: Deputy Mayor Evans?\nDEPUTY MAYOR EVANS: Aye.\nTHE CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nTHE CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "THE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\nTHE CLERK: Mayor Kelly?\n"
            "MAYOR KELLY Aye.\nDEPUTY MAYOR EVANS: Whereas, David Berry, Jr. is employed by the Township\n")
    led = build_transcript_votes("t.pdf", [PageText(page_number=33, text=text, ocr=False)], dt.date(2025, 9, 16), [])
    assert {v.commissioner: v.vote.value for v in led.votes} == {m: "AYE" for m in
                                                                ("EVANS", "TUCCI", "SCARPELLI", "PETRACCO", "KELLY")}


def test_meeting_question_reads_the_ordinance_headers_as_well_as_the_agenda() -> None:
    """An agenda need not list every ordinance introduced that night, so a question about a meeting named by its
    date also reads the ordinances whose own headers give that date, and goes to both tools."""
    from boc_agent import Route, heuristic_route, meeting_sql
    q = "What ordinances were introduced at the November 5, 2026 meeting?"
    assert heuristic_route(q) is Route.BOTH
    queries = meeting_sql(q)
    assert any("ordinance_headers" in sql and args == ("2026-11-05",) for sql, args in queries)
    assert any("agenda_items" in sql for sql, _ in queries)
    assert all(sql.lstrip().upper().startswith("SELECT") for sql, _ in queries)
    assert meeting_sql("How many NAY votes did Evans cast?") == []


def test_vote_quoted_with_apostrophes_is_read() -> None:
    """Some 2013 transcripts quote a vote with doubled apostrophes: "COMMISSIONER SCARPELLI: ''AYE''."."""
    from boc_votes import VoteValue, classify_response
    assert classify_response("''AYE''.") is VoteValue.AYE
    assert classify_response("'AYE.e''") is VoteValue.AYE
    assert classify_response("I'll abstain.") is VoteValue.ABSTAIN
    assert classify_response("'No.'") is VoteValue.NAY


def test_spoken_votes_with_leading_words_or_slips_are_read() -> None:
    """Votes found in transcripts that the reader used to leave unclassified: each one is an aye in context
    (e.g. 2019-02-19 p.53 'COMMISSIONER TUCCI: As amended, aye.'); nothing that says no is ever read as aye."""
    from boc_votes import VoteValue, classify_response
    for said in ("Ayee.", "Ayee. Okay. Resolutions, Commissioner Scarpelli.", "As amended, aye.", "Absolutely, aye.",
                 "Absolutely, aye. ,-", "Here. Aye.", "I was looking for -- aye.", "A ye ."):
        assert classify_response(said) is VoteValue.AYE, said
    assert classify_response("Here.") == "ATTENDANCE"
    assert classify_response("I have to abstain on this one .") is VoteValue.ABSTAIN
    assert classify_response("Absolutely, yes.") is VoteValue.AYE and classify_response("Here. Yes.") is VoteValue.AYE
    for unclear in ("No, aye.", "I would say no -- aye.", "If I have to abstain, yes.", "Second.",
                    "Excuse me, resolutions.", "Song and a dance, yes.", "That's the one on Franklin, yes."):
        assert classify_response(unclear) is None, unclear


def test_vote_with_an_excepted_part_keeps_the_members_words():
    """'With the exception of December 20th, aye.' counts as the member's AYE and keeps the words as a
    partial_exception, so the excepted part is never lost or read as a plain aye."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    text = ("MAYOR TUCCI: I move the minutes.\nCOMMISSIONER EVANS: Second.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: With the exception of December 20th, aye.\nMADAM CLERK: Commissioner Petracco?\n"
            "COMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Mayor Tucci?\nMAYOR TUCCI: Aye.\n")
    led = build_transcript_votes("t.pdf", [PageText(page_number=4, text=text)], dt.date(2012, 1, 3), [])
    assert ("EVANS", "AYE") in {(v.commissioner, v.vote.value) for v in led.votes}
    assert [(e.commissioner, e.reason) for e in led.exceptions if e.reason.startswith("partial")] == [
        ("EVANS", "partial_exception")]


def test_member_who_stepped_out_is_absent_for_that_vote_unless_back_in_time():
    """2021-04-06 p.46: 'MADAM CLERK: Commissioner Evans. COMMISSIONER KELLY: He stepped out.' Evans cast no vote
    on that roll call (ABSENT); a member who comes back and votes in the same roll call keeps the vote."""
    from boc_models import PageText
    from boc_votes import VoteValue, parse_transcript_rollcalls
    text = ("MADAM CLERK: Commissioner Kelly.\nCOMMISSIONER KELLY: Aye.\nMADAM CLERK: Commissioner Evans.\n"
            "COMMISSIONER KELLY: He stepped out.\nMADAM CLERK: Commissioner Petracco.\nCOMMISSIONER PETRACCO: Aye.\n"
            "MADAM CLERK: Mayor Scarpelli.\nMAYOR SCARPELLI: Aye.\n")
    (rc,) = parse_transcript_rollcalls([PageText(page_number=46, text=text)])
    assert {e.name: e.value for e in rc.entries} == {"KELLY": VoteValue.AYE, "EVANS": VoteValue.ABSENT,
                                                     "PETRACCO": VoteValue.AYE, "SCARPELLI": VoteValue.AYE}
    back = text.replace("MAYOR SCARPELLI: Aye.\n", "MAYOR SCARPELLI: Aye.\nCOMMISSIONER EVANS: Aye.\n")
    (rc,) = parse_transcript_rollcalls([PageText(page_number=46, text=back)])
    assert {e.name: e.value for e in rc.entries}["EVANS"] is VoteValue.AYE
    other = text.replace("He stepped out.", "Mayor, a question on the bills.")
    (rc,) = parse_transcript_rollcalls([PageText(page_number=46, text=other)])
    assert {e.name: e.value for e in rc.entries}["EVANS"] is None


def test_presence_follows_the_meeting():
    """2015-05-19 p.3: 'MADAM CLERK: All present, except for Mayor Petracco.' -> the Mayor is ABSENT on every vote;
    2015-12-01 p.13: 'MAYOR PETRACCO: Aye. I am going to be leaving the meeting at this point' -> ABSENT afterwards.
    'excused from voting' (a recusal) and talk of other dates never make a member absent."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes, presence_events
    call = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: {r}\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: {t}\nMADAM CLERK: Deputy Mayor Evans?\nDEPUTY MAYOR EVANS: {e}\n"
            "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: {s}\n")
    text = ("MADAM CLERK: Notice of this meeting was published in the Nutley Sun.\n"
            + call.format(r="Aye.", t="Here.", e="Here.", s="Here.")
            + "MADAM CLERK: All present, except for Mayor Petracco.\nDEPUTY MAYOR EVANS: I move the bills.\n"
              "COMMISSIONER TUCCI: Second.\n" + call.format(r="Aye.", t="Aye.", e="Aye.", s="Aye."))
    pages = [PageText(page_number=3, text=text)]
    led = build_transcript_votes("t.pdf", pages, dt.date(2015, 5, 19), [])
    got = {(v.commissioner, v.vote.value) for v in led.votes}
    assert ("PETRACCO", "ABSENT") in got and ("ROGERS", "AYE") in got
    assert not [e for e in led.exceptions if e.commissioner == "PETRACCO"]
    assert len({v.roll_call_seq for v in led.votes}) == 1          # the attendance call is not a vote
    day = dt.date(2015, 12, 1)
    known = {"ROGERS", "PETRACCO", "TUCCI", "EVANS", "SCARPELLI"}
    assert presence_events("MAYOR PETRACCO: Aye. I am going to be leaving the meeting at this point", day, known) == [
        "PETRACCO"]
    assert presence_events("MAYOR PETRACCO: Commissioner Rogers is excused from voting on this one.", day, known) == []
    assert presence_events("COMMISSIONER ROGERS: I may have to leave early once we're done.", day, known) == []
    assert presence_events("MADAM CLERK: All present, Mayor, except for Commissioner Rogers and Commissioner Petracco.",
                           day, known) == ["ROGERS", "PETRACCO"]


def test_clerk_naming_the_absent_is_not_a_call():
    from boc_votes import Turn, _is_call
    assert _is_call(Turn("THE CLERK", "All present, Mayor, except for Commissioner Rogers and Commissioner Petracco.", 16)) is None
    assert _is_call(Turn("THE CLERK", "Commissioner Rogers?", 16)) is not None
    assert _is_call(Turn("MADAM CLERK", "All present, except for Mayor Petracco.", 3)) is None
    # 2015-01-20 p.58: the closed-session resolution read by the clerk ends with the first call
    assert _is_call(Turn("MADAM CLERK", "... and other matters within the exceptions provided for by the statute. "
                                        "Commissioner Tucci?", 58)) is not None


def test_member_who_says_they_are_leaving_stays_absent_through_their_closing_words():
    """2015-12-01 p.13: 'MAYOR PETRACCO: Aye. I am going to be leaving the meeting at this point but before I leave,
    I just want to thank ...' -- the thanks that follow do not bring the Mayor back; the next votes are ABSENT."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    call = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: {p}\n")
    text = ("COMMISSIONER ROGERS: I move the resolution.\nCOMMISSIONER TUCCI: Second.\n"
            + call.format(p="Aye. I am going to be leaving the meeting at this point but before I leave")
            + "MAYOR PETRACCO: I just want to thank all the Commissioners.\nDEPUTY MAYOR EVANS: Thank you, Mayor.\n"
              "COMMISSIONER ROGERS: I move the next resolution.\nCOMMISSIONER TUCCI: Second.\n"
              "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
              "COMMISSIONER TUCCI: Aye.\n")
    led = build_transcript_votes("t.pdf", [PageText(page_number=13, text=text)], dt.date(2015, 12, 1), [])
    by_seq = {}
    for v in led.votes:
        by_seq.setdefault(v.roll_call_seq, {})[v.commissioner] = v.vote.value
    first, second = (by_seq[k] for k in sorted(by_seq))
    assert first["PETRACCO"] == "AYE" and second["PETRACCO"] == "ABSENT"


def test_a_reading_labelled_with_an_absent_members_name_does_not_bring_them_back():
    """2012-10-02: Tucci and Evans 'both absent/excused this evening'; Tucci's resolution, read for him, is labelled
    'COMMISSIONER TUCCI: Be it resolved ...' (p.18). He stays ABSENT on the votes he was not called for."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    call = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: {r}\nMADAM CLERK: Commissioner Scarpelli?\n"
            "COMMISSIONER SCARPELLI: {s}\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: {p}\n")
    text = (call.format(r="Here.", s="Here.", p="Here.")
            + "MADAM CLERK: All present, Mayor, with the exception of Commissioner Tucci and Commissioner Evans, who "
              "are both absent/excused this evening.\nCOMMISSIONER SCARPELLI: Commissioner Tucci's resolution.\n"
              "COMMISSIONER TUCCI: Be it resolved, by the Board of Commissioners of the Township of Nutley.\n"
              "COMMISSIONER SCARPELLI: I move the resolution.\nMAYOR PETRACCO: Second.\n"
            + call.format(r="Aye.", s="Aye.", p="Aye."))
    led = build_transcript_votes("t.pdf", [PageText(page_number=18, text=text)], dt.date(2012, 10, 2), [])
    got = {(v.commissioner, v.vote.value) for v in led.votes}
    assert {("TUCCI", "ABSENT"), ("EVANS", "ABSENT"), ("ROGERS", "AYE")} <= got
    assert not [e for e in led.exceptions if e.reason == "not_recorded"]


def test_clerk_repeating_a_call_after_thanks_keeps_one_roll_call():
    """2023-12-05 p.11: 'COMMISSIONER TUCCI: And personnel, aye.' 'MADAM CLERK: And personnel, thank you.
    Commissioner Tucci.' 'COMMISSIONER TUCCI: Aye.' -- one roll call; 'Commissioner 4 Scarpelli?' (a line number
    inside the call, 2011-12-06 p.47) is still a call."""
    from boc_models import PageText
    from boc_votes import Turn, _is_call, parse_transcript_rollcalls
    text = ("MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Petracco.\n"
            "COMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Commissioner Tucci.\nCOMMISSIONER TUCCI: And personnel, aye.\n"
            "MADAM CLERK: And personnel, thank you. Commissioner Tucci.\nCOMMISSIONER TUCCI: Aye.\n"
            "MADAM CLERK: And Mayor Scarpelli.\nMAYOR SCARPELLI: Aye.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=11, text=text)])
    assert [[(e.name, e.raw) for e in rc.entries] for rc in calls] == [[
        ("EVANS", "Aye."), ("PETRACCO", "Aye."), ("TUCCI", "Aye."), ("SCARPELLI", "Aye.")]]
    assert _is_call(Turn("MADAM CLERK", "Commissioner 4 Scarpelli?", 47)).group(2) == "Scarpelli"
    assert _is_call(Turn("MADAM CLERK", "Okay. Seconded by Commissioner 1 Scarpelli?", 15)) is None
    assert _is_call(Turn("MADAM CLERK", "Moved by Commissioner Rogers, seconded by Commissioner Scarpelli. "
                                        "Commissioner Rogers?", 15)).group(2) == "Rogers"


def test_answer_printed_inside_the_clerks_call_is_read():
    """2013-04-25 p.15: 'MADAM CLERK: Mayor Petracco? "AYE.' then 'MAYOR PETRACCO: II (Pause)' -- the answer was
    printed before the Mayor's label. 2014-11-25 p.29: garbled labels leave two calls and answers in one turn.
    A clerk asking who seconded ('Seconded by Commissioner Evans? Yes.') or saying more than an answer is unchanged."""
    from boc_models import PageText
    from boc_votes import parse_transcript_rollcalls, to_turns
    text = ('MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: "AYE".\nMADAM CLERK: Commissioner Tucci?\n'
            'COMMISSIONER TUCCI: "AYE".\nMADAM CLERK: Mayor Petracco?\n"AYE.\nMAYOR PETRACCO:\nII\n(Pause)\n'
            'MAYOR PETRACCO: Our budgets passed.\n')
    calls = parse_transcript_rollcalls([PageText(page_number=15, text=text)])
    assert [[(e.name, e.value.value) for e in rc.entries] for rc in calls] == [
        [("ROGERS", "AYE"), ("TUCCI", "AYE"), ("PETRACCO", "AYE")]]
    garbled = ("MADAM CLERK: Commissioner Rogers? COMMISSION3:R ROGERS: Aye.\n"
               "MADAM CLERK: Commissioner Tucci? Aye. COMMISSIOclZR TUCCI: MA8AM CLERK: Commissioner Evans? Aye .\n"
               "COMMISSIONER EVANS:\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=29, text=garbled)])
    assert [[(e.name, e.value.value) for e in rc.entries] for rc in calls] == [
        [("ROGERS", "AYE"), ("TUCCI", "AYE"), ("EVANS", "AYE"), ("PETRACCO", "AYE")]]
    kept = to_turns([PageText(page_number=4, text="MADAM CLERK: Okay. Seconded by Commissioner Evans? Yes.\n"
                                                     "MADAM CLERK: Commissioner Tucci? Yes? Okay.\n")])
    assert [(t.speaker, t.text) for t in kept] == [("MADAM CLERK", "Okay. Seconded by Commissioner Evans? Yes."),
                                                   ("MADAM CLERK", "Commissioner Tucci? Yes? Okay.")]


def test_calls_the_scan_or_the_transcript_marked_up_are_still_calls():
    """Marks after a call ('Commissioner Rogers? I', 2014-09-16 p.20), a line number after it ('Mayor Petracco. 9',
    2012-12-04 p.13), a misread title ('Corrunissioner Evans?', 'Commis sioner Petracco?') and a split label
    ('COMMIS SIONER EVANS:'); a longer tail counts only when the member called answers next."""
    from boc_models import PageText
    from boc_votes import Turn, _is_call, parse_transcript_rollcalls, to_turns
    for text in ("Commissioner Rogers? I", "Commissioner Tucci? I !", "Mayor Petracco. 9", "Corrunissioner Evans?",
                 "Conunissioner Rogers?", "Commis sioner Petracco?"):
        assert _is_call(Turn("MADAM CLERK", text, 1)), text
    for text in ("Commissioner Evans? I'm sorry", "Commissioners Rogers?", "Okay. Seconded by Corrunissioner Evans?"):
        assert not _is_call(Turn("MADAM CLERK", text, 1)), text
    assert [t.speaker for t in to_turns([PageText(page_number=1, text="COMMIS SIONER EVANS: Aye.\n")])] == [
        "COMMISSIONER EVANS"]
    text = ("MADAM CLERK: Commissioner Rogers? it I~\nCOMMISSIONER ROGERS: Aye. ~ '\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye. it II\nMADAM CLERK: Commissioner Scarpelli? ,, H u\nCOMMISSIONER SCARPELLI: Aye.\n"
            "MADAM CLERK: Mayor Petracco? Il I\nMAYOR PETRACCO: Aye.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=6, text=text)])
    assert [[e.name for e in rc.entries] for rc in calls] == [["ROGERS", "TUCCI", "SCARPELLI", "PETRACCO"]]
    # the same tail with no answer from the member called stays the clerk's words
    assert to_turns([PageText(page_number=6, text="MADAM CLERK: Commissioner Rogers? it I~\nMAYOR PETRACCO: Okay.\n")])[
        0].text == "Commissioner Rogers? it I~"


def test_member_called_again_after_an_interruption_stays_in_the_roll_call():
    """2014-02-04 p.5: Rodgers breaks in after the clerk calls Tucci; the clerk calls Tucci again -- one roll call,
    with Tucci's own answer."""
    from boc_models import PageText
    from boc_votes import parse_transcript_rollcalls
    text = ("MADAM CLERK: Commissioner Rodgers?\nCOMMISSIONER RODGERS: All except September 17th, where I abstain.\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER RODGERS: Correction. The 17th and November 19th.\n"
            "MADAM CLERK: September 17th, Commissioner?\nCOMMISSIONER RODGERS: Yes, September 17th and November.\n"
            "MADAM CLERK: Okay. Corrrrnissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=5, text=text)])
    assert [[(e.name, e.issue) for e in rc.entries] for rc in calls] == [
        [("RODGERS", ""), ("TUCCI", ""), ("EVANS", ""), ("PETRACCO", "")]]


def test_roll_call_ends_at_the_end_of_a_recording():
    """2019-05-07 p.89: the attendance call of the session continued on May 13 is not part of the meeting's last
    vote on May 7; a member said to have exited the session is away."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import parse_transcript_rollcalls, presence_events
    text = ("THE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nTHE CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n"
            "MAYOR SCARPELLI: All right. Everybody have a good Mother's Day.\n"
            "THE CLERK: Bye, everybody. The time is now 11:33. (End of Recording)\n"
            "THE CLERK: This is a continuation meeting from May 10, 2019. Commissioner Rogers is absent/excused.\n"
            "THE CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Here.\nTHE CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Here.\n")
    calls = parse_transcript_rollcalls([PageText(page_number=89, text=text)])
    assert [[e.name for e in rc.entries] for rc in calls] == [["EVANS", "SCARPELLI"], ["TUCCI", "SCARPELLI"]]
    assert presence_events("MADAM CLERK: And everyone is in favor with the exception of Mayor Cocchiola who exited "
                           "the public session at 9:13 a.m.", dt.date(2012, 1, 17), {"COCCHIOLA", "TUCCI"}) == ["COCCHIOLA"]


def test_member_not_called_after_stepping_out_is_flagged_with_the_reason():
    """2025-07-01: Scarpelli 'stepped out for a second' (p.126), was not called on the next resolution (p.128) and
    on his return asked 'can you mark me yes on the resolutions I missed' (p.129). The next vote is not guessed:
    it is flagged, with the page where he was said to have stepped out."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    call = ("MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Scarpelli.\n{s}"
            "MADAM CLERK: Mayor Kelly.\nMAYOR KELLY: Aye.\n")
    pages = [PageText(page_number=126, text="COMMISSIONER EVANS: I move the resolution.\nMAYOR KELLY: Second.\n"
                      + call.format(s="COMMISSIONER PETRACCO: Thank you. He stepped out for a second.\n")),
             PageText(page_number=128, text="COMMISSIONER EVANS: I move the resolution.\nMAYOR KELLY: Second.\n"
                      "MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Mayor Kelly.\n"
                      "MAYOR KELLY: Aye.\n"),
             PageText(page_number=129, text="COMMISSIONER EVANS: I move the resolution.\nMAYOR KELLY: Second.\n"
                      + call.format(s="COMMISSIONER SCARPELLI: Aye. And, Madam Clerk, can you mark me yes on the "
                                      "resolutions I missed, please?\n"))]
    led = build_transcript_votes("t.pdf", pages, dt.date(2025, 7, 1), [])
    by_seq = {}
    for v in led.votes:
        by_seq.setdefault(v.roll_call_seq, {})[v.commissioner] = v.vote.value
    assert by_seq[1]["SCARPELLI"] == "ABSENT" and by_seq[3]["SCARPELLI"] == "AYE"
    assert "SCARPELLI" not in by_seq[2]
    (flag,) = [e for e in led.exceptions if e.commissioner == "SCARPELLI"]
    assert flag.reason == "not_recorded" and "stepped out on p.126" in flag.raw_text


@pytest.mark.parametrize("raw,expected", [
    ("No worries. Thank you.", None),                       # Kelly to the Deputy Mayor, 2025-10-21 p.36
    ("No problem. Aye.", "AYE"),
    ("Commissioner Tucci is no, yes.", "NAY"),              # confirming 'you're voting no, correct?'
    ('No --yes on all except the Huddle is a "no".', "AYE"),
    ('I\'m voting on all but the Huddle Sports Bar, which I will vote "no".', "AYE"),
    ("I will also vote on everything but the Huddle Sports Bar, if that's legal. I'll abstain on that one.", "AYE"),
    ('I will follow suit with the Board and abstain from voting on the Huddle Inn and vote "yes" for the rest.', "AYE"),
    ("I'll abstain on that one. Aye.", "AYE"),               # one meeting's minutes excepted, 2022-11-14 p.5
    ("So with that, and with all your concerns, and they did not fall on deaf ears, I'm voting aye tonight.", "AYE"),
    ("I am not currently in a position to vote yes on this ordinance. My vote is no.", "NAY"),
    ("I'm only going to vote yes if you teach me.", None),
    ("I very happily vote yes.", "AYE"), ("Reluctantly aye.", "AYE"),
    ("Happy holidays. Aye. (Whereupon, the meeting was adjourned.)", "AYE"),
])
def test_vote_response_classification_in_context(raw, expected):
    from boc_votes import classify_response
    got = classify_response(raw)
    assert (got.value if hasattr(got, "value") else got) == expected


def _roll(text: str, page: int = 38):
    from boc_models import PageText
    from boc_votes import parse_transcript_rollcalls
    return parse_transcript_rollcalls([PageText(page_number=page, text=text)])


def test_member_correcting_a_vote_after_the_clerk_queries_it():
    """2019-02-19 p.40-41 (Ordinance 3412, defeated on purpose): Rogers says 'Aye.', the clerk asks 'No?', and Rogers
    corrects it; Evans answers after Rogers's interjection. All five NAY, the first answer kept."""
    text = ("COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\nTHE CLERK: Commissioner Rogers?\n"
            "COMMISSIONER ROGERS: Aye.\nTHE CLERK: No?\nCOMMISSIONER ROGERS: No, no. All right.\nI'm mixed up guys, sorry.\n"
            "THE CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: No.\nTHE CLERK: Commissioner Evans?\n"
            "COMMISSIONER ROGERS: Procedures.\nCOMMISSIONER EVANS: No.\nTHE CLERK: Commissioner Petracco?\n"
            "COMMISSIONER PETRACCO: No.\nTHE CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: No.\nTHE CLERK: Okay.\n")
    (rc,) = _roll(text)
    assert [(e.name, e.value.value) for e in rc.entries] == [
        ("ROGERS", "NAY"), ("TUCCI", "NAY"), ("EVANS", "NAY"), ("PETRACCO", "NAY"), ("SCARPELLI", "NAY")]
    assert rc.entries[0].corrected == "Aye."


def test_muddled_roll_call_with_late_answers_is_one_roll_call():
    """2019-02-19 p.38-39 (Ordinance 3411): members answer out of turn, the clerk comes back to Tucci after counsel
    explains, Tucci answers naming himself and Petracco answers late ('Okay, no.')."""
    text = ("COMMISSIONER EVANS: Yes. Move the ordinance.\nCOMMISSIONER TUCCI: Second.\nTHE CLERK: Commissioner Rogers?\n"
            "COMMISSIONER ROGERS: Aye.\nCOMMISSIONER EVANS: No --\nCOMMISSIONER TUCCI: No.\nCOMMISSIONER ROGERS: No.\n"
            "COMMISSIONER EVANS: No.\nCOMMISSIONER ROGERS: No.\nTHE CLERK: Commissioner Tucci, I'm sorry.\n"
            "MR.GENITEMPO: We're defeating this ordinance for purposes of --\nCOMMISSIONER ROGERS: Oh, I'm --\n"
            "COMMISSIONER EVANS: Procedurally --\nCOMMISSIONER TUCCI: Because we've reintroduced --\n"
            "COMMISSIONER EVANS: It's just a procedural requirement.\nCOMMISSIONER TUCCI: Uh-huh.\nCOMMISSIONER EVANS: So.\n"
            "THE CLERK: So, Commissioner Tucci, you're voting no, correct?\nCOMMISSIONER TUCCI: Commissioner Tucci is no, yes.\n"
            "THE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: No.\nTHE CLERK: Commissioner Petracco?\n"
            "COMMISSIONER PETRACCO: I don't know. Are you sure it's a no?\nCOMMISSIONER EVANS: It's a no.\n"
            "COMMISSIONER PETRACCO: Okay, no.\nTHE CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: No.\n")
    (rc,) = _roll(text)
    assert sorted((e.name, e.value.value) for e in rc.entries) == [
        ("EVANS", "NAY"), ("PETRACCO", "NAY"), ("ROGERS", "NAY"), ("SCARPELLI", "NAY"), ("TUCCI", "NAY")]


def test_courtesy_to_another_member_is_not_a_vote_and_the_real_call_counts():
    """2025-10-21 p.36 (RES 282-25): Kelly's 'No worries. Thank you.' to the Deputy Mayor is not a NAY; his vote is
    the 'Aye.' when the clerk calls him."""
    text = ("COMMISSIONER TUCCI: Second.\nMADAM CLERK: Deputy Mayor Evans?\nDEPUTY MAYOR EVANS: Aye. Just a minor\n"
            "modification. It doesn't change anything, but it's a clarification.\nJohn, I'm sorry. That should have been in\n"
            "there.\nMAYOR KELLY: No worries. Thank you.\nMADAM CLERK: Commissioner Tucci.\nCOMMISSIONER TUCCI: Aye.\n"
            "MADAM CLERK: Commissioner Scarpelli.\nCOMMISSIONER SCARPELLI: Aye.\nMADAM CLERK: Commissioner Petracco.\n"
            "COMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Mayor Kelly.\nMAYOR KELLY: Aye.\n")
    (rc,) = _roll(text, 36)
    assert {e.name: e.value.value for e in rc.entries} == {
        "EVANS": "AYE", "TUCCI": "AYE", "SCARPELLI": "AYE", "PETRACCO": "AYE", "KELLY": "AYE"}


def test_revote_replaces_the_first_roll_call():
    """2017-06-20 p.43-46 (RES 140-17, liquor licence renewals): the Board voted again after counsel's advice; the
    revote is the vote, the first answers are kept as exceptions, and 'the same way' repeats the last vote."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import AgendaItem, build_transcript_votes
    text = ("MAYOR SCARPELLI: The renewal of liquor licenses for the 2017-2018 licensing term.\n"
            "MADAM CLERK: I need a motion.\nMAYOR SCARPELLI: I move the Resolution.\nCOMMISSIONER TUCCI: Second.\n"
            "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: I'm voting on all but the\nHuddle Sports Bar, which "
            "I will vote \"no\".\nMADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: I will also vote on\neverything "
            "but the Huddle Sports Bar, if that's legal. I'll\nabstain on that one.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: But, having said that, I vote \"yes\" with the\nqualification that we'll review the "
            "ordinance.\nMADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: I will follow suit with\nthe Board "
            "and abstain from voting on the Huddle Inn and vote\n\"yes\" for the rest of the ordinance.\n"
            "MADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: I'll vote the same way, Madam\nClerk.\n"
            "MR. GENITEMPO: If you'd like to rescind your vote and redo the vote, you can do that.\n"
            "MAYOR SCARPELLI: Revote.\nMADAM CLERK: Revote.\nMAYOR SCARPELLI: Madam Clerk -- call the roll again.\n"
            "MADAM CLERK: Okay. Okay. So, we need a second.\nCOMMISSIONER PETRACCO: I second it.\n"
            "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: No --yes on all except the Huddle is a \"no\".\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Yes on all except Huddle which I'll vote \"no\".\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: I'll vote \"yes\" on all and I'll vote \"no\" on the "
            "Huddle.\nMADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: I will follow suit again. I'll vote "
            "\"no\" -- I vote \"yes\" on all of them except for the Huddle.\nMADAM CLERK: And Mayor Scarpelli?\n"
            "MAYOR SCARPELLI: I'm going to vote the same way, Madam Clerk.\n")
    agenda = [AgendaItem(measure_id="RES 140-17", item_type="resolution", sponsor="SCARPELLI",
                         description="Renewal of Liquor Licenses / 2017-2018 Licensing Term", page_number=2)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=43, text=text)], dt.date(2017, 6, 20), agenda)
    assert sorted((v.measure_id, v.commissioner, v.vote.value) for v in led.votes) == [
        ("RES 140-17", n, "AYE") for n in ("EVANS", "PETRACCO", "ROGERS", "SCARPELLI", "TUCCI")]
    assert len({v.roll_call_seq for v in led.votes}) == 1
    assert {x.measure_id for x in led.exceptions} == {"RES 140-17"}   # the first roll call was on the same measure
    reasons = sorted((x.commissioner, x.reason) for x in led.exceptions)
    assert reasons.count(("SCARPELLI", "superseded_by_revote")) == 1          # no duplicate notes
    assert ("SCARPELLI", "partial_nay") in reasons and ("ROGERS", "partial_nay") in reasons


def test_vote_stated_at_the_end_of_the_members_next_turn():
    """2018-04-03 p.26-28: Evans's first answer is a remark; after an exchange he ends his next turn with 'that's why I
    vote yes.' A 'Yes' opening a turn answers whoever spoke ('Yes, it was.'), unless the clerk asked for the vote."""
    text = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: So I vote yes.\nMADAM CLERK: Commissioner Evans?\n"
            "COMMISSIONER EVANS: 15 years and I probably won't be that old to be gone.\nCOMMISSIONER ROGERS: (Indiscernible).\n"
            "COMMISSIONER EVANS: I agree with you. That's my understanding and that's why I vote yes.\n"
            "COMMISSIONER PETRACCO: Thank you.\nMADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: I vote yes.\n"
            "MADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
    (rc,) = _roll(text, 26)
    assert {e.name: e.value.value for e in rc.entries}["EVANS"] == "AYE"
    text2 = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Vote on this transfer?\n"
             "MADAM CLERK: It's to close the public hearing.\nCOMMISSIONER ROGERS: Oh, to close the hearing.\n"
             "MADAM CLERK: Was that an aye, Commissioner?\nCOMMISSIONER ROGERS: Yes, it was.\n"
             "MADAM CLERK: Thank you. Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n")
    (rc2,) = _roll(text2, 75)
    assert {e.name: e.value.value for e in rc2.entries} == {"ROGERS": "AYE", "TUCCI": "AYE"}
    text3 = ("THE CLERK: Commissioner Kelly.\nCOMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Evans.\n"
             "COMMISSIONER EVANS: Thank you. The property was going to be sold to a New York developer.\n"
             "UNIDENTIFIED: (Indiscernible).\nCOMMISSIONER EVANS: Yes, it was.\nUNIDENTIFIED: (Indiscernible).\n"
             "COMMISSIONER EVANS: I know him very well. Based upon my comments, I vote yes.\n"
             "THE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n")
    (rc3,) = _roll(text3, 133)
    ev = next(e for e in rc3.entries if e.name == "EVANS")
    assert ev.value.value == "AYE" and "Based upon my comments" in ev.raw


def test_clerk_call_run_into_a_members_reading_starts_the_roll_call():
    """2017-06-20 p.17: the reporter ran the clerk's 'Commissioner Rogers?' into Tucci's reading of the closed-session
    resolution; Rogers's 'Aye.' is the first vote, and the reading is what was voted on."""
    text = ("COMMISSIONER TUCCI: Whereas, the Board of Commissioners desires to proceed to close executive session to "
            "discuss legal, personnel, contractual matters and other matters within the exceptions provided for by "
            "statute. Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n")
    (rc,) = _roll(text, 17)
    assert [e.name for e in rc.entries] == ["ROGERS", "TUCCI", "EVANS"]
    assert "executive session" in rc.window


# ---- which measure a transcript roll call is on (hearings, spoken numbers, procedural motions) ----

def _votes_on(motions: list[str], agenda=(), date=(2022, 11, 1), **kw):
    """Ledger for motions each followed by a three-member roll call; returns [(seq, measure_id, summary)]."""
    import datetime as dt
    from boc_models import PageText
    from boc_votes import build_transcript_votes
    call = ("MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Yes.\nMADAM CLERK: Commissioner Petracco?\n"
            "COMMISSIONER PETRACCO: Yes.\nMADAM CLERK: Mayor Tucci?\nMAYOR TUCCI: Yes.\n")
    text = "".join(m.rstrip("\n") + "\n" + call for m in motions)
    led = build_transcript_votes("t.pdf", [PageText(page_number=10, text=text)], dt.date(*date), list(agenda), **kw)
    return sorted({(v.roll_call_seq, v.measure_id, v.measure_summary) for v in led.votes})


def test_ordinance_numbers_read_aloud_are_recognised():
    from boc_votes import _ordinance_mentions_at
    def nums(s: str) -> list[str]:
        return [n for _, n in _ordinance_mentions_at(s)]
    assert nums("MADAM CLERK: Ordinance Number 34-65, AN ORDINANCE AMENDING CHAPTER 7") == ["3465"]     # 2021-03-02
    assert nums("MAYOR SCARPELLI: The ordinance is 3229, an ordinance to amend") == ["3229"]
    assert nums("MAYOR TUCCI: This is 3591, an ordinance amending the Code") == ["3591"]
    assert nums("so the ordinance can be heard on 3339 tonight") == ["3339"]
    # a resolution cancelling what is left of a bond ordinance is not a vote on it (RES 155-26, 2026-06-16)
    assert nums("canceling the unexpended and unappropriated balance of Ordinance No. 3592") == []


def test_spoken_number_of_an_ordinance_not_current_at_the_meeting_is_not_an_ordinance_vote():
    """2021-04-06: '34-43' was read before a motion; Ordinance 3443 was adopted on June 4, 2020 (its header), so
    the number is not that ordinance's."""
    motion = "COMMISSIONER EVANS: Ordinance Number 34-43, I move it.\nCOMMISSIONER PETRACCO: Second."
    assert [m for _, m, _ in _votes_on([motion])] == ["ORD 3443"]
    assert [m for _, m, _ in _votes_on([motion], ordinance_ok=lambda n: n != "3443")] != ["ORD 3443"]


def test_hearing_closed_on_the_only_ordinance_up_for_adoption():
    """2022-11-01 (ORD 3501, Franklin Avenue Redevelopment Plan): the hearing is opened and closed without the
    number; the one ordinance on the agenda for adoption whose title was read is the one heard."""
    from boc_votes import AgendaItem
    agenda = [AgendaItem(measure_id="ORD 3501", item_type="ordinance_adopt", sponsor="TUCCI", page_number=2,
                         description="AN ORDINANCE ADOPTING THE FRANKLIN AVENUE REDEVELOPMENT PLAN")]
    motion = ("MAYOR TUCCI: Second reading of the ordinance adopting the Franklin Avenue Redevelopment Plan. Seeing "
              "no one from the public, I need a motion to close the public hearing.\nCOMMISSIONER EVANS: So moved.\n"
              "COMMISSIONER PETRACCO: Second.")
    assert [m for _, m, _ in _votes_on([motion], agenda)] == ["HEARING ORD 3501"]


def test_procedural_motions_are_named_by_what_was_moved():
    exec_motion = ("MAYOR TUCCI: I need a motion to go into executive.\nCOMMISSIONER EVANS: So moved.\n"
                   "COMMISSIONER PETRACCO: Second.")
    # the clerk's question after the second is not the motion (2017-08-15 p.49)
    close_motion = ("MAYOR TUCCI: Could we have a motion to close the public portion of the meeting?\n"
                    "COMMISSIONER PETRACCO: Move it.\nCOMMISSIONER EVANS: Second.\nMADAM CLERK: Are we going into "
                    "executive?\nMAYOR TUCCI: Let's close this portion first.")
    hearing = ("MAYOR TUCCI: Motion to close the public hearing on the budget.\nCOMMISSIONER EVANS: So moved.\n"
               "COMMISSIONER PETRACCO: Second.")
    assert [m for _, m, _ in _votes_on([exec_motion, close_motion, hearing])] == [
        "EXEC SESSION", "PUBLIC COMMENT", "PUBLIC HEARING"]


def test_correspondence_vote_is_not_the_raffle_resolution_it_mentions():
    """2019-09-17: the clerk's correspondence vote had been taken for the raffle licence resolution read later."""
    from boc_votes import AgendaItem
    agenda = [AgendaItem(measure_id="RES 219-19", item_type="resolution", sponsor="TUCCI", page_number=3,
                         description="Raffle License - Nutley Family Service Bureau")]
    motion = ("MAYOR TUCCI: Correspondence.\nMADAM CLERK: We received a letter from the Nutley Family Service Bureau "
              "requesting a raffle license for their event.\nMAYOR TUCCI: Motion to accept the correspondence.\n"
              "COMMISSIONER EVANS: So moved.\nCOMMISSIONER PETRACCO: Second.")
    assert [m for _, m, _ in _votes_on([motion], agenda, date=(2019, 9, 17))] == ["COMMUNICATIONS"]


def test_words_like_communications_or_executive_session_inside_a_resolution_do_not_name_it():
    """2023-01-17 (RES 16-23, a contract with Hoplite Communications) and 2014-12-02 p.20 (the meeting-schedule
    resolution, which explains how executive sessions will be held)."""
    from boc_votes import AgendaItem
    agenda = [AgendaItem(measure_id="RES 16-23", item_type="resolution", sponsor="TUCCI", page_number=3,
                         description="Award contract to Hoplite Communications for information technology services")]
    vendor = ("MAYOR TUCCI: Resolution awarding a contract to Hoplite Communications for information technology "
              "services. I move the resolution.\nCOMMISSIONER EVANS: Second.")
    assert [m for _, m, _ in _votes_on([vendor], agenda, date=(2023, 1, 17))] == ["RES 16-23"]
    schedule = ("MAYOR TUCCI: Our meeting list is January 6th, January 20th and February 3rd. What we're trying to "
                "accomplish is when we do have to go into an executive session, not to keep the public waiting. I "
                "move the resolution.\nCOMMISSIONER EVANS: Second.")
    assert [m for _, m, _ in _votes_on([schedule], date=(2014, 12, 2))] == ["UNIDENTIFIED 2014-12-02#1"]


def test_agenda_number_already_used_at_an_earlier_meeting_is_not_given_to_the_next_item():
    """2024-03-05: the agenda numbers a proclamation RES 48-24, a number a signed form records for the 02-20
    closed-session resolution; the reading is unidentified, and RES 54-24 stays with its own reading."""
    from boc_votes import AgendaItem
    agenda = [AgendaItem(measure_id="RES 48-24", item_type="resolution", sponsor="TUCCI", page_number=3,
                         description="Proclaim March as Developmental Disabilities Awareness Month"),
              AgendaItem(measure_id="RES 54-24", item_type="resolution", sponsor="EVANS", page_number=3,
                         description="Award contract to Garden State Paving for road resurfacing")]
    first = ("MAYOR TUCCI: Proclaiming March as Developmental Disabilities Awareness Month. I move the resolution.\n"
             "COMMISSIONER EVANS: Second.")
    second = ("COMMISSIONER EVANS: Award of a contract to Garden State Paving for road resurfacing. I move the "
              "resolution.\nCOMMISSIONER PETRACCO: Second.")
    out = _votes_on([first, second], agenda, date=(2024, 3, 5), adopted_before=frozenset({"RES 48-24"}))
    assert [m for _, m, _ in out] == ["UNIDENTIFIED 2024-03-05#1", "RES 54-24"]
    assert "earlier meeting" in out[0][2]


def test_several_ordinances_moved_in_one_motion_are_each_voted_on():
    """2018-12-04 p.30: 'I move all three ordinances' after Ordinances 3407 and 3408 were read by number (the
    third was read by title only, so it cannot be named)."""
    motion = ("MADAM CLERK: Ordinance No. 3407, AN ORDINANCE AMENDING CHAPTER 1, on first reading. Ordinance No. "
              "3408, AN ORDINANCE AMENDING CHAPTER 2, on first reading. And an ordinance amending Chapter 3.\n"
              "MAYOR SCARPELLI: I move all three ordinances.\nCOMMISSIONER EVANS: Second.")
    out = _votes_on([motion], date=(2018, 12, 4))
    assert [(s, m) for s, m, _ in out] == [(1, "ORD 3407"), (1, "ORD 3408")]
    assert all("moved in one motion" in summary for _, _, summary in out)
