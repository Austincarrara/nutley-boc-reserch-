"""Meeting recordings: download failures stay isolated, transcripts are searchable and citable,
and private details are removed before indexing."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

URL_OK = "https://example.test/meeting-a.m4a"
URL_BAD = "https://example.test/meeting-b.m4a"
URL_NEXT = "https://example.test/meeting-c.m4a"


@pytest.fixture
def kb(tmp_path, monkeypatch):
    monkeypatch.setenv("BOC_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BOC_SQLITE_PATH", str(tmp_path / "boc.sqlite3"))
    monkeypatch.setenv("BOC_CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setenv("BOC_PDF_DIR", str(tmp_path / "pdfs"))
    monkeypatch.setenv("BOC_MEDIA_DIR", str(tmp_path / "media"))
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    from boc_config import get_settings
    get_settings.cache_clear()
    from boc_db import connect
    from boc_scrape import init_scrape_schema
    conn = connect()
    init_scrape_schema(conn)
    conn.executemany(
        "INSERT INTO media_links VALUES (?,?,?,?,?,?)",
        [(URL_OK, "portal", "2026-06-16", "1", "audio", "Meeting A"),
         (URL_BAD, "portal", "2026-06-09", "2", "audio", "Meeting B"),
         (URL_NEXT, "portal", "2026-06-02", "3", "audio", "Meeting C")])
    conn.commit()
    yield conn, tmp_path
    conn.close()
    get_settings.cache_clear()


def _write_stub(url, dest_dir, sess=None):
    if url == URL_BAD:
        raise RuntimeError("host refused the download")
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / (url.rsplit("/", 1)[-1])
    path.write_bytes(b"fake-audio-" + url.encode())
    return path


def _transcribe(path: Path, meeting_date: str | None):
    from boc_media import SegmentDraft
    if "meeting-a" in path.name:
        return [
            SegmentDraft(83_000, 90_000, "The clerk will call the roll on Resolution 12-26.",
                         "SPEAKER_01", "automatic"),
            SegmentDraft(95_000, 102_000,
                         "My name is Jane Resident and I live at 14 Oak Street. Call 123-45-6789.",
                         "", "unknown"),
        ]
    return [SegmentDraft(5_000, 9_000, "The meeting of June second is called to order.", "", "unknown")]


def test_redact_drops_ssn_address_and_dependent_name():
    from boc_media import redact_transcript
    text = redact_transcript("My daughter Anna spoke. SSN 123-45-6789 at 14 Oak Street.")
    assert "123-45-6789" not in text and "14 Oak Street" not in text and "Anna" not in text
    assert "[redacted SSN]" in text and "[redacted address]" in text


def test_failed_download_does_not_stop_the_run_and_done_recordings_are_skipped(kb):
    from boc_media import sync_media
    conn, _tmp = kb
    first = sync_media(conn, download=_write_stub, transcribe=_transcribe, limit=0, minutes=0)
    assert first["transcribed"] == 2 and first["failed"] == 1
    status = dict(conn.execute("SELECT url, status FROM media_recordings"))
    assert status[URL_OK] == "transcribed" and status[URL_NEXT] == "transcribed"
    assert status[URL_BAD] == "failed"
    second = sync_media(conn, download=_write_stub, transcribe=_transcribe, limit=0, minutes=0)
    # the failed one is retried; the two finished ones are not transcribed again
    assert second["transcribed"] == 0 and second["failed"] == 1
    assert conn.execute("SELECT COUNT(*) FROM media_segments").fetchone()[0] == 3


def test_transcript_is_searchable_and_private_details_are_not_indexed(kb):
    from boc_media import source_file_for, sync_media
    from boc_rag import keyword_search
    conn, tmp = kb
    sync_media(conn, download=_write_stub, transcribe=_transcribe, limit=0, minutes=0)
    src = source_file_for(URL_OK, "2026-06-16")
    page = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = 2", (src,)).fetchone()[0]
    assert "123-45-6789" not in page and "Oak Street" not in page
    hits = keyword_search("Resolution 12-26", k=5)
    assert any(h[0].source_file == src and URL_OK in h[0].text for h in hits)
    assert not list((tmp / "media").glob("*"))  # the recording is deleted after transcription


def test_recording_citation_needs_the_timestamp_and_the_exact_segment(kb):
    from boc_media import source_file_for, sync_media
    from boc_models import Citation
    import boc_agent
    conn, _tmp = kb
    sync_media(conn, download=_write_stub, transcribe=_transcribe, limit=0, minutes=0)
    src = source_file_for(URL_OK, "2026-06-16")
    ok, note, fixed = boc_agent.verify_citation(Citation(
        source_file=src, page_number=1, quote="The clerk will call the roll on Resolution 12-26."))
    assert ok and fixed.timestamp == "00:01:23" and fixed.recording_url == URL_OK
    assert fixed.speaker_basis == "automatic" and "uncertain" in note
    bad, msg, _ = boc_agent.verify_citation(Citation(
        source_file=src, page_number=1, timestamp="00:09:00",
        quote="The clerk will call the roll on Resolution 12-26."))
    assert not bad and "timestamp" in msg
    missing, msg, _ = boc_agent.verify_citation(Citation(
        source_file=src, page_number=1, quote="The clerk refused to call the roll."))
    assert not missing and "not found verbatim" in msg


def test_minutes_confirm_a_speaker(kb):
    from boc_media import confirm_speaker
    conn, _tmp = kb
    conn.execute(
        "INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, title, page_count) "
        "VALUES ('abc', 'minutes.pdf', '2026-06-16', 'minutes', 'Minutes', 1)")
    conn.execute(
        "INSERT INTO pages VALUES ('minutes.pdf', 1, "
        "'COMMISSIONER SCARPELLI: The clerk will call the roll on Resolution 12-26.', 0)")
    speaker, basis = confirm_speaker(
        conn, "2026-06-16", "The clerk will call the roll on Resolution 12-26.", "SPEAKER_01", "automatic")
    assert basis == "minutes" and speaker == "SCARPELLI"


def test_youtube_only_queue_is_newest_first_and_respects_the_hour_budget(kb):
    from boc_media import SegmentDraft, pending_youtube_only, sync_youtube_only
    conn, _tmp = kb
    conn.execute("DELETE FROM media_links")
    conn.executemany(
        "INSERT INTO media_links VALUES (?,?,?,?,?,?)",
        [("https://youtu.be/oldvideo1", "portal", "2026-07-07", "1", "video", "July"),
         ("https://youtu.be/newvideo1", "portal", "2026-12-15", "2", "video", "December"),
         ("https://example.test/june.m4a", "portal", "2026-06-16", "3", "audio", "June audio"),
         ("https://youtu.be/junevideo", "portal", "2026-06-16", "3", "video", "June video")])
    conn.commit()
    pending = pending_youtube_only(conn)
    assert [r["meeting_date"] for r in pending] == ["2026-12-15", "2026-07-07"]

    def fake(url, day):
        return [SegmentDraft(0, 1000, "The Board meeting is called to order.", "", "unknown")]

    report = sync_youtube_only(conn, max_hours=1, transcribe=fake, duration=lambda url: 2400)
    assert report["transcribed"] == 1 and report["stopped_for_budget"]
    done = conn.execute("SELECT meeting_date FROM media_recordings WHERE status='transcribed'").fetchone()[0]
    assert done == "2026-12-15"


def test_youtube_watch_url_and_gemini_segment_offsets():
    from boc_media import _segments_from_gemini_json, youtube_watch_url
    assert youtube_watch_url("https://youtu.be/UIxLgGyWo20") == "https://www.youtube.com/watch?v=UIxLgGyWo20"
    raw = '{"segments":[{"start":"00:00:05","end":"00:00:09","speaker":"","text":"The meeting is called to order."}]}'
    segs = _segments_from_gemini_json(raw, 480_000)
    assert segs[0].start_ms == 485_000 and segs[0].text.startswith("The meeting")


def test_portal_event_video_url_is_catalogued(monkeypatch):
    """Meetings after mid-2026 publish the recording only as event_video_url."""
    import datetime as dt
    from boc_scrape import discover_portal

    payload = [{
        "id": 98497, "title": "Board of Commissioners Meeting", "start_date_short": "2026-12-15",
        "location": "", "description": "", "event_video_url": "https://youtu.be/UIxLgGyWo20",
        "video_meeting_link": "https://nutleynj-org.zoom.us/j/1",
        "agenda_links": [], "audio_links": [], "video_links": [],
    }]

    class _Resp:
        text = __import__("json").dumps(payload)

    monkeypatch.setattr("boc_scrape._get", lambda *a, **k: _Resp())
    monkeypatch.setattr("boc_scrape.time.sleep", lambda *_: None)
    _meetings, _docs, media = discover_portal(object(), start=dt.date(2026, 12, 1), end=dt.date(2026, 12, 31))
    assert [m.url for m in media] == ["https://youtu.be/UIxLgGyWo20"]
    assert media[0].kind == "video" and media[0].meeting_date == dt.date(2026, 12, 15)


def test_broken_catalogue_url_is_repaired():
    from boc_media import repair_url
    broken = ("https://www.nhttps://www.nutleynj.org/media/Meetings%20and%20Agendas/"
              "Board%20of%20Commissioners/2020/Audio/BOC%20Meeting%20Audio%20-%2010-20-20.m4a"
              "utleynj.org/media/x.m4a")
    assert repair_url(broken).endswith("10-20-20.m4a")
    assert repair_url(broken).startswith("https://www.nutleynj.org/")
