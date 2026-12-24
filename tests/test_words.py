"""The words behind an abstention or a vote against, votes against one item of a list, and lines the Board took off a
bill list. The names of measures are made up; the sentences have the shapes found in the transcripts."""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import pytest

import boc_agent
import boc_words as bw
import report_boc
from boc_db import connect
from boc_models import PageText
from boc_payments import BillList, PaymentLine, apply_corrections, store_bill_list
from boc_votes import build_transcript_votes, parse_transcript_rollcalls, store_transcript, to_turns

DAY = "2014-03-18"
MINUTES = "2014-03-18_minutes_Minutes_aaaaaa.pdf"
FORM = "2014-03-18_resolution_Resolutions_bbbbbb.pdf"
CALL = "MADAM CLERK: Commissioner {0}?\nCOMMISSIONER {1}: {2}\n"


def roll(**answers: str) -> str:
    return "".join(CALL.format(k.title(), k.upper(), v) for k, v in answers.items())


def pages(*texts: str) -> list[PageText]:
    return [PageText(page_number=i, text=t) for i, t in enumerate(texts, 1)]


def sitting(*texts: str) -> bw.Sitting:
    pp = pages(*texts)
    return bw.Sitting(MINUTES, to_turns(pp), parse_transcript_rollcalls(pp))


@pytest.fixture
def db():
    conn = connect(Path(":memory:"))
    for src, kind, fmt in ((MINUTES, "minutes", "transcript"), (FORM, "resolution", "text")):
        conn.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, title, page_count, ocr_pages, "
                     "ingested_at, doc_format) VALUES (?, ?, ?, ?, '', 3, 0, '', ?)", (src, src, DAY, kind, fmt))
    return conn


def add_pages(conn, src: str, *texts: str) -> None:
    conn.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?, ?, ?, 0)",
                     [(src, i, t) for i, t in enumerate(texts, 1)])


def add_vote(conn, mid: str, who: str, vote: str, src: str, page: int, seq: int, basis: str, action: str = "approval",
             table: str = "votes") -> None:
    cols = "source_file, page_number, meeting_date, measure_id, commissioner, vote, action, roll_call_seq, vote_basis"
    row = [src, page, DAY, mid, who, vote, action, seq, basis]
    if table == "votes":
        cols += ", measure_summary, measure_match"
        row += ["a contract", "certified_record" if basis == "certified_grid" else "number_read"]
    conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({','.join('?' * len(row))})", row)


@pytest.mark.parametrize("said, kept", [
    ("I abstain. I do some business with Example Insurance.", "I abstain. I do some business with Example Insurance."),
    ("Abstain. Moving on to resolutions. Commissioner Evans, because it is late?", "Abstain."),
    ("I'll abstain. WHEREAS, the Township has a conflict of dates", "I'll abstain."),
    ("Okay. I'm going to abstain.", "Okay. I'm going to abstain."),
])
def test_answer_stops_where_the_next_item_begins(said, kept):
    assert bw._answer(said) == kept


@pytest.mark.parametrize("words, why", [
    ("I recuse myself due to conflict.", True), ("ABSTAINED DUE TO CONFLIECT", True), ("I abstain on the advice of counsel.", True),
    ("I abstain; I'm a member of the --", True), ("I was absent so I'll abstain also.", True),
    ("Abstain.", False), ("Commissioner Petracco Abstained, Commissioner Evans Absent/Excused.", False)])
def test_words_that_give_a_reason(words, why):
    assert bool(bw.REASON.search(words)) is why


def test_long_remarks_are_cut_at_sentences():
    text = "The road is long. " * 40 + "I have to abstain on that one. " + "The road is long. " * 40
    got = bw._sentences(text, 120)
    assert "I have to abstain on that one." in got and got.startswith("… ") and got.endswith(" …") and len(got) < 130


def test_words_from_the_discussion_belong_to_the_vote_that_follows_them():
    s = sitting("COMMISSIONER EVANS: On the first one I have to abstain, because my cousin works there.\n"
                "MAYOR ROGERS: I move Resolution 10-14.\nCOMMISSIONER PETRACCO: Second.\n"
                + roll(Evans="Abstain.", Petracco="Aye.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n",
                "MAYOR ROGERS: I move Resolution 11-14.\nCOMMISSIONER PETRACCO: Second.\n"
                "COMMISSIONER EVANS: I'll recuse myself; I'm on that committee.\n"
                "MR. EXAMPLE: Commissioner Petracco, you have to abstain too.\n"
                + roll(Evans="Abstain.", Petracco="Abstain.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n")
    first = bw.spoken_words(s, "EVANS", 1, "ABSTAIN", "RES 10-14", alone=False)
    second = bw.spoken_words(s, "EVANS", 2, "ABSTAIN", "RES 11-14", alone=False)
    assert [(k, w) for k, _, w, _ in first] == [("answer", "Abstain."), ("said before", "On the first one I have to abstain, because "
                                                                         "my cousin works there.")]
    assert [(k, w) for k, _, w, _ in second] == [("answer", "Abstain."), ("said before", "I'll recuse myself; I'm on that committee.")]
    told = bw.spoken_words(s, "PETRACCO", 2, "ABSTAIN", "RES 11-14", alone=False)
    assert ("said to the member", "MR. EXAMPLE", "Commissioner Petracco, you have to abstain too.", 2) in told


def test_earlier_words_count_when_they_name_the_measure_or_nothing_else_was_abstained_on():
    s = sitting("COMMISSIONER EVANS: I will abstain on 11-14, I'm a member.\nMAYOR ROGERS: I move Resolution 10-14.\n"
                "COMMISSIONER PETRACCO: Second.\n" + roll(Evans="Aye.", Petracco="Aye.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n",
                "MAYOR ROGERS: I move it.\nCOMMISSIONER PETRACCO: Second.\n"
                + roll(Evans="Abstain.", Petracco="Aye.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n")
    kinds = lambda mid, alone: [k for k, *_ in bw.spoken_words(s, "EVANS", 2, "ABSTAIN", mid, alone)]
    assert kinds("RES 11-14", False) == ["answer", "said before"]
    assert kinds("RES 12-14", False) == ["answer"]
    assert kinds("RES 12-14", True) == ["answer", "said before"]


def test_rebuild_joins_the_form_the_spoken_answer_and_the_clerks_note(db):
    add_pages(db, MINUTES, "MAYOR ROGERS: I move Resolution 10-14.\nCOMMISSIONER PETRACCO: Second.\n"
              + roll(Evans="Aye.", Petracco="I abstain. I do some business with them.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n",
              "Moved. Commissioner Evans abstained due to conflict. All others aye.")
    add_vote(db, "RES 10-14", "PETRACCO", "ABSTAIN", FORM, 5, 1, "certified_grid")
    add_vote(db, "RES 10-14", "PETRACCO", "ABSTAIN", MINUTES, 1, 1, "transcript", table="spoken_votes")
    add_vote(db, "RES 9-14", "EVANS", "ABSTAIN", MINUTES, 2, 2, "minutes_summary")
    add_vote(db, "RES 8-14", "EVANS", "NAY", MINUTES, 1, 3, "transcript", action="superseded")
    for _ in range(2):                                        # the form is posted twice; its note counts once
        db.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner, raw_text, reason, "
                   "basis) VALUES (?, 5, ?, 'RES 10-14', 'PETRACCO', 'ABSTAINED', 'clerk_note', 'certified_grid')", (FORM, DAY))
    stats = bw.rebuild(db)
    assert (stats["votes"], stats["votes_without_words"], stats["votes_with_a_reason"]) == (2, 0, 2)
    got = [tuple(r) for r in db.execute("SELECT measure_id, commissioner, kind, words, reason, page_number FROM vote_words ORDER BY 1, 3")]
    assert got == [("RES 10-14", "PETRACCO", "answer", "I abstain. I do some business with them.", 1, 1),
                   ("RES 10-14", "PETRACCO", "form", "ABSTAINED", 0, 5),
                   ("RES 9-14", "EVANS", "minutes", "Commissioner Evans abstained due to conflict.", 1, 2)]
    assert bw.rebuild(db) == stats                            # building again adds nothing
    words = report_boc.vote_words(db, "PETRACCO", DAY, "RES 10-14")
    assert words == f"\"I abstain. I do some business with them.\" (`{MINUTES}` p.1)"


def test_a_relatives_name_is_left_out_of_the_report(db):
    db.execute("INSERT INTO vote_words (meeting_date, measure_id, commissioner, vote, kind, speaker, words, reason, source_file, "
               "page_number) VALUES (?, 'ORD 9001', 'EVANS', 'ABSTAIN', 'answer', 'COMMISSIONER EVANS', "
               "'I''m going to abstain as Mr. Example is a relative of mine.', 1, ?, 3)", (DAY, MINUTES))
    said = report_boc.vote_words(db, "EVANS", DAY, "ORD 9001")
    assert "Example" not in said and "as [a private individual] is a relative of mine" in said


def test_a_spoken_answer_under_a_signed_form_is_kept_with_its_own_page(db):
    add_vote(db, "RES 10-14", "EVANS", "ABSTAIN", FORM, 5, 1, "certified_grid")
    text = ["MAYOR ROGERS: I move Resolution 10-14.\nCOMMISSIONER PETRACCO: Second.\nMADAM CLERK: Commissioner Evans?\n",
            "COMMISSIONER EVANS: I abstain.\n" + CALL.format("Petracco", "PETRACCO", "Aye.") + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n"]
    ledger = build_transcript_votes(MINUTES, pages(*text), dt.date.fromisoformat(DAY), [])
    for _ in range(2):
        store_transcript(db, MINUTES, dt.date.fromisoformat(DAY), ledger)
    rows = [tuple(r) for r in db.execute("SELECT measure_id, commissioner, vote, page_number FROM spoken_votes")]
    assert rows == [("RES 10-14", "EVANS", "ABSTAIN", 2)]
    assert db.execute("SELECT COUNT(*) FROM votes WHERE commissioner = 'EVANS'").fetchone()[0] == 1


@pytest.mark.parametrize("said, reason", [
    ("Yes, on all but Purchase Order 1300. I vote no on that.", "partial_nay"),
    ("I vote yes, with the exception of Item 14-01934, which I'm voting no on.", "partial_nay"),
    ("Aye, except for June 5th.", "partial_exception"),
    ("Aye, with the exception of Item Number 14-00890, which I abstain on.", "partial_abstention")])
def test_a_no_on_one_item_is_told_apart_from_an_exception(said, reason):
    text = ("MAYOR ROGERS: Bills, Madam Clerk?\nMADAM CLERK: The bill list for March 18, 2014.\nCOMMISSIONER EVANS: Move the bills.\n"
            "COMMISSIONER TUCCI: Second.\n" + roll(Evans="Aye.", Tucci=said) + "MADAM CLERK: Mayor Rogers?\nMAYOR ROGERS: Aye.\n")
    ledger = build_transcript_votes(MINUTES, pages(text), dt.date.fromisoformat(DAY), [])
    assert ("TUCCI", "AYE") in {(v.commissioner, v.vote.value) for v in ledger.votes}
    assert [(e.commissioner, e.reason) for e in ledger.exceptions if e.reason.startswith("partial")] == [("TUCCI", reason)]


def test_lines_taken_off_a_bill_list_no_longer_count(db, tmp_path):
    lst = "2014-03-18_bill_list_Bill_List_cccccc.pdf"
    path = tmp_path / "corrections.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow("bill_list po_number printed approved minutes_file page_number words note".split())
        w.writerow([lst, "14-00001", "2500.00", "0", MINUTES, 4, "I'm going to pull it.", "before the vote"])
        w.writerow([lst, "14-00002", "38625.00", "19875.00", MINUTES, 5, "The correct amount is $19,875.", "by a vote"])
        w.writerow([lst, "14-00009", "1.00", "0", MINUTES, 5, "Pull it.", ""])
    lines = [PaymentLine(page_number=1, line_no=i, po_number=f"14-0000{i}", vendor=f"Vendor {i}", amount=a,
                         by_department={"revenue_finance": a}, raw_line=f"14-0000{i} Vendor {i} {a:,.2f}")
             for i, a in ((1, 2500.0), (2, 38625.0), (3, 10.0))]
    store_bill_list(db, lst, DAY, BillList(source_file=lst, lines=lines))
    for _ in range(2):                                        # applying them again changes nothing
        assert apply_corrections(db, path) == {"corrected": 2, "line_not_found": 1}
    rows = db.execute("SELECT po_number, amount, revenue_finance, public_works, check_note, raw_line FROM payments ORDER BY po_number").fetchall()
    assert [(r[0], r[1], r[2], r[3]) for r in rows] == [("14-00001", 0, 0, None), ("14-00002", 19875, 19875, None), ("14-00003", 10, 10, None)]
    assert rows[0][4].startswith("pulled: before the vote") and "38,625.00" in rows[1][4] and rows[0][5].endswith("2,500.00")


def test_the_agent_looks_up_the_words(db):
    sql = [s for s, _ in boc_agent.template_sql("Why did Commissioner Petracco abstain on Resolution 66-15?")]
    assert any("FROM vote_words" in s and "measure_id IN (?)" in s for s in sql) and any("FROM spoken_votes" in s for s in sql)
    general = boc_agent.words_sql("Has anyone voted against a bill?", [], [], "NAY", [], [])
    assert any("partial_nay" in s for s, _ in general)
    assert boc_agent.words_sql("When does the Board meet?", [], [], None, [], []) == []
    for s, params in general + boc_agent.words_sql("Why did Evans vote no in 2012?", ["EVANS"], [], "NAY", ["2012"], ["Salary"]):
        db.execute(s, params).fetchall()                      # every query runs
