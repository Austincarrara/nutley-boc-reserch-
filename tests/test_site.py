"""The Township website (boc_site.py): its pages are stored once as text, its roster and list of mayors are
copied with the years exactly as printed and tied to a member only by full name, and its notice files are
listed once each, blank forms left out."""
import boc_site as bs
from boc_db import connect

_ROSTER = """<html><body><div id="evo_interior_content_body">
<p>Board of Commissioners - 1912 to Present</p>
<table><tr><td>Name</td><td>Years Served</td><td>Name</td><td>Years Served</td></tr>
<tr><td>Abram Blum</td><td></td><td>Carl A. Orechio</td><td>1956-1968</td></tr>
<tr><td>Ernest P. Cook</td><td></td><td>Carmen A. Orechio</td><td>1968-2008</td></tr>
<tr><td>Rudolph G. Schaaf</td><td></td><td>John V. Kelly</td><td>1988-1996</td></tr>
<tr><td>George A. Rogers</td><td></td><td>Mauro G. Tucci</td><td>2000-</td></tr>
<tr><td>Edgar W. Wright</td><td></td><td>John V. Kelly, III</td><td>2020-</td></tr>
</table></div><div>Contact Info</div></body></html>"""

_MAYORS = """<html><body><div id="evo_interior_content_body"><table>
<tr><td>Name</td><td>Years Served</td></tr>
<tr><td>John V. Kelly, III</td><td>2024 -</td></tr>
<tr><td>Mauro G. Tucci</td><td><p>2020 - May 2022</p><p>February - May 2012</p></td></tr>
<tr><td>Peter C. Scarpelli</td><td>2000&nbsp;-&nbsp;2004</td></tr>
</table></div></body></html>"""


def test_the_roster_reads_side_by_side_lists_one_line_per_person():
    body, links = bs.page_text(_ROSTER)
    lines = body.split("\n")
    assert "Name | Years Served" in lines
    assert lines[lines.index("Name | Years Served") + 1:][:4] == ["Abram Blum", "Carl A. Orechio | 1956-1968",
                                                                   "Ernest P. Cook", "Carmen A. Orechio | 1968-2008"]
    assert links == []


def test_members_are_matched_by_full_name_never_by_surname():
    rows = bs.roster_rows(_ROSTER, "commissioners", "roster.html")
    keyed = {r[2]: r[7] for r in rows}
    assert keyed["Carmen A. Orechio"] == "ORECHIO" and keyed["Carl A. Orechio"] is None
    assert keyed["John V. Kelly, III"] == "KELLY" and keyed["John V. Kelly"] is None
    assert keyed["Mauro G. Tucci"] == "TUCCI" and keyed["George A. Rogers"] is None
    tucci = next(r for r in rows if r[2] == "Mauro G. Tucci")
    assert tucci[3:7] == ("2000-", 2000, None, 1)                   # printed as running to date
    assert next(r for r in rows if r[2] == "Abram Blum")[3:7] == ("", None, None, 0)


def test_each_mayoral_period_is_its_own_row_as_printed():
    rows = bs.roster_rows(_MAYORS, "mayors", "mayors.html")
    assert [(r[2], r[3], r[4], r[5], r[6], r[7]) for r in rows] == [
        ("John V. Kelly, III", "2024 -", 2024, None, 1, "KELLY"),
        ("Mauro G. Tucci", "2020 - May 2022", 2020, 2022, 0, "TUCCI"),
        ("Mauro G. Tucci", "February - May 2012", 2012, 2012, 0, "TUCCI"),
        ("Peter C. Scarpelli", "2000 - 2004", 2000, 2004, 0, "SCARPELLI")]


def test_inline_markup_stays_inside_its_sentence():
    page = ('<div id="evo_interior_content_body"><p><strong>Mauro G. Tucci</strong> is currently serving his '
            'seventh term.<br>Elected in May 2000.</p><script>var x;</script></div>')
    body, _ = bs.page_text(page)
    assert body.split("\n") == ["Mauro G. Tucci is currently serving his seventh term.", "Elected in May 2000."]


def test_notice_year_pages_are_recognised_from_the_hub():
    assert bs._NOTICE_YEAR_HREF.search("/2025PublicNotices")
    assert bs._NOTICE_YEAR_HREF.search("https://www.nutleynj.org/2020-public-notices")
    assert not bs._NOTICE_YEAR_HREF.search("/media/Public Notices/2026/file.pdf")


def test_notice_files_are_listed_once_and_blank_forms_are_left_out():
    page = ('<div id="evo_interior_content_body">'
            '<a href="/media/Public Notices/2021/Awarded Contracts/2021 Award of Contract Basso Reso 70-21.pdf">'
            'Collection and Hauling of Commingled Recycling Material</a>'
            '<a href="/media/Public%20Notices/2021/Awarded%20Contracts/2021%20Award%20of%20Contract%20Basso%20Reso'
            '%2070-21.pdf">again</a>'
            '<a href="/media/Public Notices/2022/2022 Change Order No 1 Advanced Mechanical Reso 204-22.pdf">'
            'Change Order #1</a>'
            '<a href="/media/Forms-Permits-Applications/Municipal Clerk\'s Office/OPRA Request Form.pdf">OPRA</a>'
            '<a href="/media/Forms-Permits-Applications/Roche/Kingsland Street Redevelopment Plan.pdf">Download</a>'
            '<a href="http://www.irs.gov/pub/irs-pdf/fw9.pdf">W-9</a>'
            '<a href="/news/post/1/">a news post</a></div>')
    links = bs.notice_links(page, "2021 Public Notices")
    assert [t for _, t in links] == [
        "2021 Public Notices: Collection and Hauling of Commingled Recycling Material (2021 Award of Contract "
        "Basso Reso 70-21)",
        "2021 Public Notices: 2022 Change Order No 1 Advanced Mechanical Reso 204-22",
        "2021 Public Notices: Kingsland Street Redevelopment Plan"]
    assert links[0][0].startswith("https://www.nutleynj.org/media/Public%20Notices/2021/")


def test_a_page_at_two_addresses_is_stored_once_and_an_edit_replaces_it(tmp_path):
    conn = connect(tmp_path / "site.sqlite3")
    conn.executescript(bs.SCHEMA)
    a, b = "https://www.nutleynj.org/Mayor-X", "https://www.nutleynj.org/Commissioner-X"
    assert bs.store_page(conn, a, "Mayor X - Biography", "X has served since 2020.", []) == "added"
    assert bs.store_page(conn, b, "Commissioner X - Biography", "X has served since 2020.", []) == "duplicate"
    assert bs.store_page(conn, a, "Mayor X - Biography", "X has served since 2020.", []) == "unchanged"
    assert bs.store_page(conn, a, "Mayor X - Biography", "X has served since 2020 and chairs it.", []) == "updated"
    rows = [tuple(r) for r in conn.execute("SELECT source_file, document_type FROM processed_files")]
    assert rows == [("undated_township_page_Mayor-X.html", "township_page")]
    assert [tuple(r) for r in conn.execute("SELECT text FROM pages")] == [
        ("Mayor X - Biography\nX has served since 2020 and chairs it.",)]
    assert tuple(conn.execute("SELECT duplicate_of FROM township_pages WHERE url = ?", (b,)).fetchone()) == (a,)
