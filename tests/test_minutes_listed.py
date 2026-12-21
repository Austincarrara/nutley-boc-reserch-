"""Reading the minutes an agenda puts up for the Board's approval (its MINUTES heading), as laid out from 2008 to
2026: lettered items, two-column lists, continued meetings, executive-session groups, bullets and page breaks."""
from __future__ import annotations

import datetime as dt

from report_boc import minutes_listed


def dates(text: str) -> list[str]:
    return [d.isoformat() for d, *_ in minutes_listed(text)]


def notes(text: str) -> dict[str, str]:
    return {d.isoformat(): n for d, n, *_ in minutes_listed(text)}


def test_a_lettered_item_and_a_note_line_2008() -> None:
    text = ("MINUTES:\na. April 15, 2008/Public Hearing & Adoption 2008 Municipal Budget\n"
            "**Roll Call Commissioner Evans, Commissioner Tucci & Mayor Cocchiola\n"
            "COMMUNICATIONS/CORRESPONDENCE: (2)\na. Communication/Nutley Family Service Bureau/Nutley Fall 5/October 12, 2008\n")
    assert notes(text) == {"2008-04-15": "Public Hearing & Adoption 2008 Municipal Budget"}


def test_two_columns_and_a_note_on_its_own_line_2009() -> None:
    text = ("MINUTES: (18)\nJune 2, 2008 September 4, 2008(Comm. Scarpelli Absent/Excused)\n"
            "July 15, 2008 (Commissioner Tucci Absent/Excused) September 30, 2008 (Special Meeting)\n"
            "(Commissioner Evans Absent/Excused @ 9/30/08 Meeting)\n"
            "July 16, 2008 (Continued Meeting) October 21, 2008\n"
            "COMMUNICATIONS/CORRESPONDENCE: (2)\na. Letter/Holy Family Church/Seeking Permission/September 27, 2009 Sunday\n")
    assert dates(text) == ["2008-06-02", "2008-09-04", "2008-07-15", "2008-09-30", "2008-07-16", "2008-10-21"]
    n = notes(text)
    assert n["2008-09-30"] == "Special Meeting" and n["2008-07-16"] == "Continued Meeting" and n["2008-06-02"] == ""


def test_a_continued_meeting_and_a_date_inside_a_note_2013() -> None:
    text = ("MINUTES:\nOctober 2, 2012 & Continued Meeting October 5, 2012 - Commissioner Tucci\n"
            "Absent/Excused, Commissioner Evans Absent/Excused at the October 2, 2012 meeting,\n"
            "October 16, 2012 - Mayor Petracco Absent/Excused\nCOMMUNICATIONS/CORRESPONDENCE:\n")
    assert dates(text) == ["2012-10-02", "2012-10-05", "2012-10-16"]
    n = notes(text)
    assert n["2012-10-02"] == "" and n["2012-10-05"].startswith("Continued Meeting")


def test_executive_session_groups_and_dates_broken_over_lines_2014() -> None:
    text = ('MINUTES:\nRegular Meetings: January 24, 2014, February 4, 2014, February 18, 2014 & March 4,\n2014\n'
            'Executive Session "2012": January 20, 2012, January 25, 2012, February 7, 2012,\n'
            'February 10, 2012, April 17, 2012, May 14, 2012, July 3, 2012, July 17, 2012, August 7,\n'
            '2012, August 21, 2012.\nCOMMUNICATIONS/CORRESPONDENCE:\n')
    n = notes(text)
    assert [d for d in n if d.startswith("2014")] == ["2014-01-24", "2014-02-04", "2014-02-18", "2014-03-04"]
    assert all(n[d] == "" for d in n if d.startswith("2014"))
    assert "2012-08-07" in n and "2012-05-14" in n
    assert all("Executive" in n[d] for d in n if d.startswith("2012"))


def test_bullets_a_page_break_and_an_empty_list() -> None:
    text = ("MINUTES:\n\u2756 November 7, 2024 (continued on November 8, 2024)\nEP/RMC/CMC/24\n"
            "Agenda - Tuesday, December 17, 2024\n\u2756 November 21, 2024\nEXECUTIVE MINUTES:\nCOMMUNICATIONS:\n")
    assert dates(text) == ["2024-11-07", "2024-11-08", "2024-11-21"]
    assert notes(text)["2024-11-08"] == "continued on"
    workshop = "MINUTES:\n\uf076 May 7, 2024\n\uf076 May 10, 2024 (Budget Workshop)\nEXECUTIVE MINUTES:\nCOMMUNICATIONS:\n"
    assert notes(workshop) == {"2024-05-07": "", "2024-05-10": "Budget Workshop"}
    empty = ("MINUTES:\nNone.\nCOMMUNICATIONS/CORRESPONDENCE: (1)\n"
             "a. North Jersey District Water Supply Commission/Meeting Minutes November 26, 2008\n")
    assert minutes_listed(empty) == []
    assert minutes_listed("ROLL CALL:\nCommissioner Evans\n") == []
    assert minutes_listed(workshop)[1][0] == dt.date(2024, 5, 10)
