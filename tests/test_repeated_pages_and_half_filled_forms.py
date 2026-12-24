"""Pages of one transcript bound into another meeting's file, signed forms filled in for one member only, and forms whose
vote-table label or first page the scan or the file's order had hidden."""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import boc_votes as bv
from boc_db import SCHEMA, connect
from boc_dedupe import SCHEMA as DEDUPE_SCHEMA
from boc_dedupe import find_repeated_pages, mark_repeated_pages, pages_repeated
from boc_ingest import _VOTE_GRID, _pages_from_db, describe_signed_forms
from boc_models import DocumentType, PageText, VoteValue
from boc_votes import MeasureTexts, certified_attachment_start, load_agenda, parse_agenda, store_agenda

FORM = "BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\nResolution\nIntroduced by: {who} Date: {day}\nSeconded by: {second} No. {no}\n"


# ---- one transcript inside another ----------------------------------------------------------------------------------

def talk(meeting: str, n: int) -> str:
    """A page of a hearing nobody would say twice: every line carries the meeting's and the page's own words."""
    return "\n".join(f"{who}: On {meeting} item {n} line {k} the {w} of block {n * 100 + k} was raised by a resident of {meeting} street."
                     for k, (who, w) in enumerate([("COMMISSIONER TUCCI", "drainage"), ("MR. KELLY", "sidewalk"), ("MAYOR PETRACCO", "lighting"),
                                                   ("MADAM CLERK", "paving"), ("COMMISSIONER EVANS", "assessment")]))


def two_meetings(shared: int, spoken: bool = True) -> sqlite3.Connection:
    """April's transcript, and August's with ``shared`` pages of April's after its own page 6."""
    c = connect(Path(":memory:"))
    c.executescript(DEDUPE_SCHEMA)
    for src, day in (("april.pdf", "2013-04-25"), ("august.pdf", "2013-08-06")):
        c.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, page_count, ocr_pages, "
                  "ingested_at, doc_format) VALUES (?, ?, '', ?, 'minutes', '', 40, 0, '', 'transcript')", (src, src, day))
    april = {n: talk("April", n) if spoken else f"Resolution form {n} " + " ".join(f"word{n}x{k}" for k in range(60)) for n in range(1, 21)}
    august = {n: talk("August", n) for n in range(1, 7)}
    for k in range(shared):
        # the person speaking for the Mayor differs in the second file, as on April 25 and August 6, 2013
        august[7 + k] = april[5 + k].replace("MAYOR PETRACCO", "DEPUTY MAYOR EVANS")
    for src, pages in (("april.pdf", april), ("august.pdf", august)):
        c.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)", [(src, n, t) for n, t in pages.items()])
    return c


def test_the_rest_of_another_meetings_transcript_is_found_and_left_out():
    """`2013-08-06_minutes_Minutes_5613d8.pdf` p.30-61 are the April 25, 2013 transcript's p.27-58."""
    c = two_meetings(shared=10)
    found = find_repeated_pages(c)
    assert [(s, p, f, q) for s, p, f, q, _ in found] == [("august.pdf", 7 + k, "april.pdf", 5 + k) for k in range(10)]
    assert mark_repeated_pages(c, found) == (10, ["august.pdf"])
    assert mark_repeated_pages(c, found) == (10, [])                     # nothing changed the second time
    assert pages_repeated(c, "august.pdf") == set(range(7, 17)) and pages_repeated(c, "april.pdf") == set()
    assert [p.page_number for p in _pages_from_db(c, "august.pdf")] == [1, 2, 3, 4, 5, 6]


def test_a_few_shared_pages_or_shared_forms_are_not_a_repeated_transcript():
    assert find_repeated_pages(two_meetings(shared=4)) == []
    assert find_repeated_pages(two_meetings(shared=10, spoken=False)) == []


# ---- signed forms ---------------------------------------------------------------------------------------------------

def certified(monkeypatch, marks: dict[str, list[VoteValue]], notes: dict[str, str]) -> bv.CertifiedResult:
    import pdf2image
    from PIL import Image

    grid = bv.GridRead(1, list(marks), marks, not any(marks.values()), notes)
    monkeypatch.setattr(pdf2image, "convert_from_path", lambda *a, **k: [Image.new("L", (10, 10), 255)])
    monkeypatch.setattr(bv, "read_vote_grid", lambda *a, **k: grid)
    text = FORM.format(who="Commissioner Joseph P. Scarpelli", day="May 21, 2024", second="Commissioner Mauro G. Tucci", no="117-24") + (
        "BE IT RESOLVED that Commissioner Thomas J. Evans be appointed Director of the Department of Revenue and Finance.\n"
        "at a meeting held May 21, 2024\nRecord of Vote")
    return bv.parse_certified_document(Path("x.pdf"), [PageText(page_number=1, text=text, ocr=False)], DocumentType.RESOLUTION, year=2024,
                                       meeting_date=dt.date(2024, 5, 21))


def test_a_form_marked_for_the_member_appointed_only_is_no_record_of_the_vote(monkeypatch):
    """RES 117-24: 'ABSTAIN' typed ahead under Evans, the other four columns blank, the form unsigned."""
    marks = {"EVANS": [VoteValue.ABSTAIN], "TUCCI": [], "SCARPELLI": [], "PETRACCO": [], "KELLY": []}
    res = certified(monkeypatch, marks, {"EVANS": "ABSTAIN"})
    assert res.votes == []
    (x,) = [e for e in res.exceptions if e.reason == "grid_incomplete"]
    assert x.measure_id == "RES 117-24" and "EVANS: 'ABSTAIN' in the row Not Voting" in x.raw_text


def test_a_form_with_four_members_marked_is_a_vote(monkeypatch):
    marks = {"EVANS": [VoteValue.ABSTAIN], "TUCCI": [VoteValue.AYE], "SCARPELLI": [VoteValue.AYE], "PETRACCO": [VoteValue.AYE], "KELLY": []}
    res = certified(monkeypatch, marks, {})
    assert {v.commissioner: v.vote for v in res.votes} == {"EVANS": VoteValue.ABSTAIN, "TUCCI": VoteValue.AYE,
                                                           "SCARPELLI": VoteValue.AYE, "PETRACCO": VoteValue.AYE}
    assert not [e for e in res.exceptions if e.reason == "grid_incomplete"]


def test_a_packet_that_is_nothing_but_forms_starts_at_its_first_page():
    """`2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf`: p.1 is Resolution 116-24, the Mayor's appointment."""
    first = PageText(page_number=1, ocr=False, text=FORM.format(who="Commissioner Alphonse Petracco", day="May 21, 2024",
                                                               second="Commissioner Mauro G. Tucci", no="116-24")
                     + "BE IT RESOLVED that John V. Kelly, III be appointed as Mayor of the Township of Nutley\nRecord of Vote")
    assert certified_attachment_start([first]) == 0


def test_the_vote_tables_label_as_the_scans_print_it():
    for words in ("Record of Vote", "Record f Vote", "Record 0f Vote", "RecordofVote", "Not  Voting", "Absent/Excused"):
        assert _VOTE_GRID.search(words), words
    assert not _VOTE_GRID.search("the record of those voting for the budget")


def test_an_appointment_is_described_by_the_forms_own_words():
    """No. 141-22: the agenda line names the sponsor ('Commissioner Mauro G. Tucci'), the form whom it appoints."""
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    day = dt.date(2022, 5, 17)
    store_agenda(c, "a.pdf", day, parse_agenda([PageText(page_number=1, ocr=False, text=(
        "RESOLUTIONS (1):\nCommissioner Tucci (1):\nNo. 141-22/Appointment of the Mayor/ Commissioner Mauro G. Tucci\n"))]))
    c.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, "
              "roll_call_seq, measure_match, vote_basis) VALUES ('p.pdf', 1, '2022-05-17', 'RES 141-22', 'x', 'EVANS', 'AYE', 'adoption', 0, "
              "'certified', 'certified_grid')")
    text = FORM.format(who="Commissioner Mauro G. Tucci", day="May 17, 2022", second="Commissioner Alphonse Petracco", no="141-22") + (
        "BE IT RESOLVED by the Board of Commissioners of the Township of Nutley, County of Essex, State of New Jersey, that Commissioner "
        "Joseph P. Scarpelli be appointed as Mayor of the Township of Nutley for the term of two years.")
    describe_signed_forms(c, day, load_agenda(c, day), MeasureTexts({"RES 141-22": text}))
    said = c.execute("SELECT measure_summary FROM votes").fetchone()[0]
    assert "Scarpelli be appointed as Mayor" in said
