"""The Township news importer on pages laid out like nutleynj.org's news posts (title, hidden 'Published on' date,
image column, body column), and its rule that a post's text is stored once."""
from __future__ import annotations

from boc_db import connect
from boc_news import BOARD_WORDS, NewsPost, listing_ids, parse_post, store

PAGE = """<html><head><title>Township of Nutley New Jersey - Notice</title></head><body>
<div id="evo_interior_application_content_wrapper"><div id="evo_interior_content">
<div id="evo_interior_breadcrumbs"></div>
<div id="evo_interior_title">Sunshine Notice - Board of Commissioners Special Meeting</div>
<span id="evo_main_content" tabindex="-1"></span><div class="wrapper wrapper-newspost">
  <h4 class="news_post_date" style="display:none;">Published on November 30, 2026</h4>
  <div class="v2_news_post_grid">
    <div class="v2_news_post_image_column"><img src="/media/x.png" alt="x"></div>
    <div class="v2_news_post_body_column">
      <div class="fr-view"><p>PLEASE TAKE NOTICE that the Board of Commissioners will hold a Special Meeting on
      Thursday, December 3, 2026&nbsp;at 9:00 a.m.</p><p>Formal action <b>may</b> be taken.</p>
      <ul><li>Ordinance No. 3630</li><li>Ordinance No. 3631</li></ul>
      <p><a href="https://www.nutleynj.org/media/notice.pdf">Notice (PDF)</a></p></div>
    </div>
  </div>
</div>
<div id="evo_footer"><p>Township of Nutley, 1 Kennedy Drive</p></div>
</div></div></body></html>"""


def test_a_post_is_read_as_its_title_date_and_body() -> None:
    p = parse_post(PAGE, 23555)
    assert p is not None
    assert p.title == "Sunshine Notice - Board of Commissioners Special Meeting"
    assert p.published_on.isoformat() == "2026-11-30" and p.source_file == "2026-11-30_news_23555.html"
    assert p.text.splitlines()[:2] == [p.title, "Published on November 30, 2026"]
    assert "Thursday, December 3, 2026 at 9:00 a.m." in p.text
    assert "- Ordinance No. 3630\n- Ordinance No. 3631" in p.text
    assert "Kennedy Drive" not in p.text and "x.png" not in p.text      # the footer and image are not the post
    assert p.links == ["https://www.nutleynj.org/media/notice.pdf"]
    assert BOARD_WORDS.search(p.text)
    assert not BOARD_WORDS.search("Thanksgiving Weather Alert\nA coastal storm is expected on Thursday.")


def test_listing_ids_keep_the_order_shown_once_each() -> None:
    doc = ('<a href="/news/post/23579/">a</a><a href="/news/post/23579/">a</a>'
           '<a href="https://www.nutleynj.org/news/post/23573/">b</a>')
    assert listing_ids(doc) == [23579, 23573]


def test_a_post_is_stored_once_and_an_edit_replaces_it(tmp_path) -> None:
    conn = connect(tmp_path / "news.sqlite3")
    p = parse_post(PAGE, 23555)
    assert store(conn, p) == "added"
    assert store(conn, p) == "unchanged"
    # the same text posted again under another id is a duplicate, not a second document
    again = NewsPost(**{**p.model_dump(), "post_id": 23556, "url": "https://www.nutleynj.org/news/post/23556/"})
    assert store(conn, again) == "duplicate"
    assert conn.execute("SELECT COUNT(*) FROM processed_files WHERE document_type = 'news'").fetchone()[0] == 1
    assert conn.execute("SELECT duplicate_of FROM township_news WHERE post_id = 23556").fetchone()[0] == 23555
    edited = NewsPost(**{**p.model_dump(), "body": p.body + "\nUPDATED: the meeting will start at 10:00 a.m."})
    assert store(conn, edited) == "updated"
    rows = conn.execute("SELECT source_file, sha256 FROM processed_files WHERE document_type = 'news'").fetchall()
    assert len(rows) == 1 and rows[0][0] == "2026-11-30_news_23555.html"
    text = conn.execute("SELECT text FROM pages WHERE source_file = ?", (rows[0][0],)).fetchone()[0]
    assert "10:00 a.m." in text
    assert conn.execute("SELECT COUNT(*) FROM chunks WHERE source_file = ?", (rows[0][0],)).fetchone()[0] >= 1


def test_a_sunshine_notice_gives_the_meeting_it_announces() -> None:
    """A date change gives the new date; a special session gives its own date; an event the Board only hosts
    (the 2023 ANCHOR workshop) is not a Board meeting notice."""
    import datetime as dt

    from boc_news import notice_meeting
    change = ("PLEASE TAKE NOTICE , in accordance with the Open Public Meeting Law, Chapter 231, P.L. 1975, the regular "
              "public meeting of the Board of Commissioners of the Township of Nutley, Essex County, State of New Jersey "
              "for Wednesday, July 5, 2023 has been changed to Thursday, July 6 at 7:00 PM ; and\n"
              "PLEASE TAKE NOTICE, that formal action will be taken; and")
    got = notice_meeting("Sunshine Notice: Date Change of July 5, 2023 Board of Commissioners Meeting", change,
                         dt.date(2023, 6, 9))
    assert got is not None and got[0] == dt.date(2023, 7, 6)
    assert got[1].startswith("PLEASE TAKE NOTICE , in accordance with the Open Public Meeting Law")
    special = ("SUNSHINE NOTICE\nSPECIAL EXECUTIVE MEETING FOR\nCONTRACT NEGOTIATIONS\nBOARD OF COMMISSIONERS\n"
               "PLEASE TAKE NOTICE, the Board of Commissioners will hold a special executive session meeting in "
               "accordance with N.J.S.A 10:4-11, on Tuesday, December 10, 2024 at 11:00 A.M.; and\n"
               "PLEASE TAKE NOTICE, that no formal action will be taken.")
    got = notice_meeting("Special BOC Executive Session Meeting - Tuesday, December 10, 2024 @ 11am", special,
                         dt.date(2024, 11, 25))
    assert got is not None and got[0] == dt.date(2024, 12, 10)
    anchor = ("Assemblyman Ralph Caputo and the Board of Commissioners will be hosting an Essex County ANCHOR workshop "
              "for any homeowners or renters that have questions. Representatives will be here in Nutley on Wednesday, "
              "February 8, 2023 from 2:00 PM - 6:30 PM.")
    assert notice_meeting("ANCHOR Program Workshop to be held on Wednesday, February 8, 2023", anchor,
                          dt.date(2023, 1, 30)) is None
