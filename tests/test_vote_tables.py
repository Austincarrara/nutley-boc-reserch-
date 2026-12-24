"""The Record of Vote tables: a column headed in misread type, a line or a bottom rule the scan lost, a mark typed off its
cell's middle, an older form filed again, the certification's own date, and the forms read by eye. Tables are drawn here
in the forms' own layout; each test names the page it stands for."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from boc_members import grid_roster
from boc_models import VoteValue
from boc_votes import (CertifiedResult, _former_member, _headed_by_member, _lost_lines, _off_centre_mark, _store_form_read_by_eye,
                       _vote_rows, forms_read_by_eye, parse_certification_date, read_vote_grid)

D = dt.date
BOARD = {"COCCHIOLA", "TUCCI", "EVANS", "PETRACCO", "SCARPELLI"}


# ---- whose column ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("heading", ["Commissioner Evans", "Conunissioner Evans", "Cormnissioner Tucci", "Comiussio ner Evans",
                                     "Ivkayor John V. Kelly, IIT (Via Zoom)", "Mayor Cocchiola"])
def test_a_members_column_whatever_the_scan_made_of_its_title(heading):
    assert _headed_by_member(heading, {"KELLY", "EVANS", "TUCCI"})


def test_the_row_labels_are_no_members_column():
    assert not _headed_by_member("Record of Vote", BOARD) and not _headed_by_member("Not Voting", BOARD)


def test_a_column_of_somebody_who_was_not_on_the_board():
    """2021-06-01 p.14 ends with the last page of a resolution of August 6, 2019, vote table and all."""
    now, exact = grid_roster(D(2021, 6, 1))
    assert exact and _former_member("?ROGERS", now) == "ROGERS"
    assert _former_member("?KELLY", now) == ""


# ---- lines the scan lost ---------------------------------------------------------------------------------------------

def test_a_bottom_rule_the_scan_lost_is_put_back():
    """67 forms of 2010-2013 had been read without their last row, Absent/Excused."""
    tried = list(_vote_rows([[1000, 1080, 1120, 1160, 1200]], 1700))
    assert tried[0] == ([1000, 1080, 1120, 1160, 1200, 1240], True, True)        # six lines, proved by the last label
    assert ([1000, 1080, 1120, 1160, 1200], False, False) in tried


def test_a_line_broken_by_a_hole_punch_is_put_back():
    """2013-02-05 p.81: 'Commissioner Rogers' and his mark had been read as part of the row labels."""
    band = np.zeros((200, 1100), dtype=bool)
    lines = [50, 200, 350, 500, 650, 800, 950]
    for x in lines:
        band[:, x: x + 3] = True
    band[60:140, 200:203] = False                                                 # the punch
    assert _lost_lines(band, [x for x in lines if x != 200]) == pytest.approx(lines, abs=4)
    assert _lost_lines(band, lines) == lines


# ---- a table drawn as the forms print it -----------------------------------------------------------------------------

def form(marks: dict[str, str], x_of_mark: float = 0.5, bottom: bool = True) -> Image.Image:
    """A page with the vote table of five members and ``marks`` ({'Tucci': 'Absent/Excused'})."""
    img = Image.new("L", (1700, 2200), 255)
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(26)
    rows, names = ["Yes", "No", "Not Voting", "Absent/Excused"], ["Evans", "Tucci", "Scarpelli", "Petracco", "Cocchiola"]
    xs = [120, 380] + [380 + 236 * k for k in range(1, 6)]
    ys = [1700, 1790, 1840, 1890, 1940, 1990]
    for y in ys[: None if bottom else -1]:
        draw.line([(xs[0], y), (xs[-1], y)], fill=0, width=3)
    for x in xs:
        draw.line([(x, ys[0]), (x, ys[-1])], fill=0, width=3)
    draw.text((140, 1715), "Record of Vote", fill=0, font=font)
    for r, label in enumerate(rows):
        draw.text((140, ys[r + 1] + 10), label, fill=0, font=font)
    for c, name in enumerate(names):
        title = "Mayor" if name == "Cocchiola" else "Commissioner"
        draw.multiline_text((xs[c + 1] + 20, 1708), f"{title}\n{name}", fill=0, font=font)
        r = rows.index(marks.get(name, "Yes"))
        big = ImageFont.load_default(36)
        draw.text((xs[c + 1] + 236 * (x_of_mark if name == "Cocchiola" else 0.5) - 12, ys[r + 1] + 4), "X", fill=0, font=big)
    return img


def read(img: Image.Image) -> dict[str, list[VoteValue]]:
    grid = read_vote_grid(img, set(BOARD), 1, True)
    return dict(grid.marks) if grid else {}


def test_the_drawn_table_is_read():
    assert read(form({"Tucci": "Absent/Excused"})) == {
        "EVANS": [VoteValue.AYE], "TUCCI": [VoteValue.ABSENT], "SCARPELLI": [VoteValue.AYE], "PETRACCO": [VoteValue.AYE],
        "COCCHIOLA": [VoteValue.AYE]}


def test_a_mark_in_the_row_below_a_lost_bottom_rule():
    assert read(form({"Tucci": "Absent/Excused"}, bottom=False))["TUCCI"] == [VoteValue.ABSENT]


def test_a_mark_at_the_cells_edge():
    """Mayor Cocchiola's 'Yes' on RES 259-10 stands against the left border (2010-11-23 p.217)."""
    assert read(form({}, x_of_mark=0.13))["COCCHIOLA"] == [VoteValue.AYE]


def test_specks_are_not_a_mark():
    dark = np.zeros((200, 236), dtype=bool)
    dark[60:63, 20:23] = True
    assert _off_centre_mark(dark, 0, 236, [(0, 50), (50, 100), (100, 150), (150, 200)]) is None


# ---- the certification's date ----------------------------------------------------------------------------------------

def test_the_certifications_date_is_not_a_meeting_the_resolution_cites():
    """RES 23-13 (Jan 15, 2013) renews a contract awarded 'at a meeting held May 4, 2010'; the Board of 2010 had been read
    into its vote table, and Mayor Cocchiola, who had left, given a vote."""
    cites = "WHEREAS, at a meeting held May 4, 2010 the Board awarded a contract;\n"
    lead = "I, Evelyn Rosario, Township Clerk, do hereby certify that the foregoing is a true copy of a resolution adopted "
    assert parse_certification_date(cites + lead + "by the Board at a regular meeting held ~~~") is None
    assert parse_certification_date(cites + lead + "at a regular meeting held January 15, 2013") == D(2013, 1, 15)
    assert parse_certification_date("adopted at a regular meeting held October 6. 2026") == D(2026, 10, 6)


# ---- forms read by eye ------------------------------------------------------------------------------------------------

def test_the_forms_read_by_eye_name_members_and_votes():
    forms = [row for pages in forms_read_by_eye().values() for row in pages.values()]
    assert forms
    for row in forms:
        res = CertifiedResult()
        _store_form_read_by_eye(res, int(row["page_number"]), row, None)
        board, _ = grid_roster(D.fromisoformat(row["meeting_date"]))
        assert {v.commissioner for v in res.votes} <= board, row["source_file"]
        assert len({v.commissioner for v in res.votes}) == len(res.votes)
