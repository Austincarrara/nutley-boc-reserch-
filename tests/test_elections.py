"""Nutley commissioner election results from the Essex County Clerk (an outside record): the Clerk's results page and
the results site's JSON are read line by line, and who sat afterwards comes from the Board's records."""
import gzip
import json
import sqlite3

import boc_elections as be

COUNTY_PAGE = """<html><body><div>The Essex County Clerk's Office 2012 Non-Partisan Municipal Election Election Date:
05/08/2012 Last Update: 04/15/2016 04:13 PM</div><ul><li>Nutley For Commissioner</li><li>Orange-For Mayor</li></ul>
<table><tr><td>Nutley For Commissioner</td><td>20/20</td><td>100.00%</td></tr><tr><td>Under Votes</td><td>7778</td>
<td>Over Votes</td><td>0</td></tr><tr><td>Vote Count</td><td>Percent</td></tr>
<tr><td>- Alphonse &#39;Al&#39; PETRACCO</td><td>3,727</td><td>16.27%</td></tr>
<tr><td>- Steven ROGERS</td><td>2,078</td><td>9.07%</td></tr>
<tr><td>- Frederick SCALERA</td><td>1,950</td><td>8.51%</td></tr>
<tr><td>Write-In</td><td>43</td><td>0.19%</td></tr><tr><td>Total</td><td>7,798</td><td>100.00%</td></tr></table>
<div>Orange-For Mayor ...</div></body></html>"""


def test_the_clerks_page_is_read_from_its_nutley_contest():
    c = be.parse_county_page(COUNTY_PAGE)
    assert (c.election_date, c.election, c.reporting, c.last_updated) == (
        "2012-05-08", "2012 Non-Partisan Municipal Election", "20/20", "04/15/2016 04:13 PM")
    assert [(n, v, p) for n, v, p, _ in c.candidates] == [
        ("Alphonse 'Al' PETRACCO", 3727, 16.27), ("Steven ROGERS", 2078, 9.07), ("Frederick SCALERA", 1950, 8.51)]
    assert c.candidates[0][3] == "- Alphonse 'Al' PETRACCO 3,727 16.27%"       # the line as printed
    assert (c.under_votes, c.write_in, c.total) == (7778, 43, 7798)
    assert sum(v for _, v, _, _ in c.candidates) + c.write_in == c.total


def test_the_results_site_json_and_its_not_final_status():
    summary = gzip.compress(json.dumps([
        {"C": "Belleville Council", "CH": ["A"], "V": [1], "PCT": [100.0], "PR": 1, "TP": 1},
        {"C": "Nutley For Commissioner", "CH": ["NON - Mauro G. Tucci", "NON - Joseph P. Scarpelli",
                                                "NON - Maria Hamlin", "Write-In"],
         "V": [4586, 4586, 2870, 156], "PCT": [14.6, 14.6, 9.14, 0.5], "PR": 1, "TP": 2}]).encode())
    settings = json.dumps({"settings": {"electiondetails": {"electiondate": "5/12/2020", "chkisfinalupload": False,
                                                            "internalname": "2020 May Special Election"}},
                           "websiteupdatedat": "5/15/2020 6:48:24 PM EDT"}).encode()
    c = be.parse_clarity(summary, settings)
    assert c.election_date == "2020-05-12" and c.reporting == "1/2" and c.write_in == 156
    assert c.status == "results site, not marked final (1 of 2 reporting units counted)"
    assert [(n, v) for n, v, _, _ in c.candidates] == [
        ("Mauro G. Tucci", 4586), ("Joseph P. Scarpelli", 4586), ("Maria Hamlin", 2870)]
    assert be.places([v for _, v, _, _ in c.candidates]) == [1, 1, 3]        # a tie shares its place


def test_members_and_who_sat_afterwards_come_from_the_boards_records():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE member_terms (member_key TEXT, person TEXT, start_date TEXT, end_date TEXT)")
    conn.executemany("INSERT INTO member_terms VALUES (?,?,?,?)", [
        ("KELLY", "John V. Kelly, III", "2020-05-19", None),
        ("SCARPELLI", "Peter Scarpelli", None, "2008-05-20"),
        ("SCARPELLI", "Joseph P. Scarpelli", "2008-05-20", None)])
    assert be.member_key(conn, "John V. KELLY III") == "KELLY"
    assert be.member_key(conn, "Joseph P. SCARPELLI") == "SCARPELLI"
    assert be.member_key(conn, "Maria HAMLIN") is None
    assert be.seated_after(conn, "KELLY", "John V. KELLY III", "2016-05-10") == 0     # ran in 2016, not seated
    assert be.seated_after(conn, "KELLY", "John V. Kelly III", "2020-05-12") == 1
    assert be.seated_after(conn, None, "Maria HAMLIN", "2020-05-12") is None
