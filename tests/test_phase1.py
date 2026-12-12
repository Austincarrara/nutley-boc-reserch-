"""Phase 1 verification: core pipeline on real Nutley PDFs (two meetings, Oct 6 and Oct 20, 2026).

Covers: SHA-256 de-duplication, per-page OCR fallback, agenda parsing, certified
Record-of-Vote grids (digital and scanned), transcript roll calls, exception handling
(no guessed votes), read-only SQL guardrails, citation verification, and the agent in
evidence mode (no API key needed).
"""

from __future__ import annotations

import datetime as dt
import os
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
    from boc_ingest import ingest_file
    from boc_models import DocumentMeta, DocumentType
    conn = connect()
    stats = {}
    for name, dtype, date, title in SAMPLES:
        meta = DocumentMeta(source_file=name, meeting_date=dt.date.fromisoformat(date),
                            document_type=DocumentType(dtype), title=title)
        stats[name] = ingest_file(FIX / name, meta, conn)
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
        CREATE TABLE agenda_items (meeting_date TEXT, measure_id TEXT);""")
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
