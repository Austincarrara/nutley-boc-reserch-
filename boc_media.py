"""Download meeting recordings and store timestamped transcripts as citable evidence.

Recordings stay out of git (``data/media/``, deleted after a successful transcription).
The database keeps the transcript segments, the recording URL, and the search chunks.

Backends, in order unless ``BOC_TRANSCRIBE_BACKEND`` says otherwise:
* ``whisper`` — local faster-whisper (CPU). Timestamps come from the model. Speaker labels
  are automatic only when the speaker names themselves or the minutes of that meeting
  print the same words beside a named speaker; otherwise the speaker is unknown.
* ``gemini`` — the existing ``GOOGLE_API_KEY``, audio split into short pieces and throttled
  by ``BOC_GEMINI_RPM``. Speaker labels from the model are marked automatic.

A failed download is recorded and the run continues. A recording already transcribed is
skipped. ``BOC_TRANSCRIBE_MAX_PER_RUN`` and ``BOC_TRANSCRIBE_MINUTES`` of 0 mean no cap.

    python boc_media.py              # transcribe pending recordings within the configured budget
    python boc_media.py --all        # ignore the per-run budget
    python boc_media.py --status     # counts by status
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import shutil
import sqlite3
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import requests

from boc_config import get_settings
from boc_models import Chunk, DocumentType
from boc_rag import index_chunks, init_fts

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS media_recordings (
    url             TEXT PRIMARY KEY,
    meeting_date    TEXT,
    kind            TEXT,
    title           TEXT,
    source_file     TEXT,
    status          TEXT NOT NULL DEFAULT 'pending',
    error           TEXT,
    sha256          TEXT,
    duration_s      REAL,
    backend         TEXT,
    transcribed_at  TEXT
);
CREATE TABLE IF NOT EXISTS media_segments (
    source_file     TEXT NOT NULL,
    seq             INTEGER NOT NULL,
    url             TEXT NOT NULL,
    meeting_date    TEXT,
    start_ms        INTEGER NOT NULL,
    end_ms          INTEGER NOT NULL,
    timestamp       TEXT NOT NULL,
    speaker         TEXT,
    speaker_basis   TEXT NOT NULL,
    text            TEXT NOT NULL,
    PRIMARY KEY (source_file, seq)
);
CREATE INDEX IF NOT EXISTS ix_media_segments_url ON media_segments(url);
CREATE INDEX IF NOT EXISTS ix_media_recordings_status ON media_recordings(status);
"""

_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_STREET = re.compile(
    r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){0,3}"
    r"(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Place|Pl|Terrace|Ter|Boulevard|Blvd|Way|Circle|Cir)\b\.?",
)
_DEPENDENT_NAME = re.compile(
    r"(?i)\b((?:my|our|his|her|their)\s+(?:son|daughter|child|children|dependent)s?)\s+"
    r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
)
_YOUNG = re.compile(
    r"(?i)\byears? old\b|\bhigh school\b|\b(?:senior|junior|sophomore|freshman) (?:in|at)\b|"
    r"\bmy (?:mom|dad|teacher)\b|\b(?:kindergarten|grade school|middle school)\b"
)
_CHILD_WORDS = re.compile(
    r"(?i)\b(?:students?|scouts?|troop|little league|pupils?|valedictorian|class of)\b"
)
_SENSITIVE = re.compile(
    r"(?i)\bhandicap\w*|\bdisab\w+|\bvictims?\b|\bmedical (?:leave|condition)|\bdonat\w+ sick|\bsick (?:days?|leave)"
)
_PROPER = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b")
_OFFICIAL = re.compile(
    r"(?i)\b(?:commissioner|mayor|clerk|counsel|attorney|director|chief|lieutenant|captain)\b"
)
_SELF_NAMED = re.compile(
    r"\b(?:[Mm]y name is|[Ii] am|[Ii]'m)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)"
)
_AUDIO_EXT = re.compile(r"\.(m4a|mp3|wma|wav|mp4|aac|ogg|webm)(?:$|\?)", re.I)
_YT = re.compile(r"youtu\.?be|youtube\.com", re.I)

# Injected by tests. Signature: (audio_path, meeting_date) -> list[SegmentDraft]
Transcriber = Callable[[Path, str | None], list["SegmentDraft"]]


@dataclass
class SegmentDraft:
    start_ms: int
    end_ms: int
    text: str
    speaker: str = ""
    speaker_basis: str = "unknown"


def init_media_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def repair_url(url: str) -> str:
    """The catalogue holds one concatenated portal URL; recover the real file link."""
    found = re.findall(r"https://www\.nutleynj\.org/[^\s]+?\.(?:m4a|mp3|wma|wav|mp4)", url, re.I)
    if found and (url.count("https://") > 1 or url.startswith("https://www.nhttps://")):
        return found[0]
    return url


def timestamp_of(ms: int) -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms // 1000, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def source_file_for(url: str, meeting_date: str | None) -> str:
    digest = hashlib.sha256(url.encode()).hexdigest()[:12]
    day = meeting_date or "undated"
    return f"{day}_transcript_{digest}.txt"


def redact_transcript(text: str) -> str:
    """Drop the same private details the rest of the knowledge base leaves out."""
    text = _SSN.sub("[redacted SSN]", text)
    text = _STREET.sub("[redacted address]", text)
    text = _DEPENDENT_NAME.sub(lambda m: f"{m.group(1)} [redacted]", text)
    if _YOUNG.search(text) or _CHILD_WORDS.search(text):
        text = _PROPER.sub("[redacted]", text)
    if _SENSITIVE.search(text):
        def hide(m: re.Match[str]) -> str:
            window = text[max(0, m.start() - 40): m.end() + 40]
            if _OFFICIAL.search(window):
                return m.group(0)
            return "[redacted]"
        text = _PROPER.sub(hide, text)
    return text


def _speaker_from_text(text: str) -> tuple[str, str]:
    m = _SELF_NAMED.search(text)
    if m:
        return m.group(1), "self_named"
    return "", "unknown"


def confirm_speaker(conn: sqlite3.Connection, meeting_date: str | None, quote: str,
                    speaker: str, basis: str) -> tuple[str, str]:
    """A name is confirmed when that meeting's minutes print the same words beside it."""
    if not meeting_date or len(quote) < 12:
        return speaker, basis
    needle = re.sub(r"\s+", " ", quote).strip()[:80]
    rows = conn.execute(
        "SELECT p.text FROM pages p JOIN processed_files f USING (source_file) "
        "WHERE f.meeting_date = ? AND f.document_type = 'minutes'",
        (meeting_date,),
    ).fetchall()
    for (page,) in rows:
        flat = re.sub(r"\s+", " ", page or "")
        at = flat.lower().find(needle.lower())
        if at < 0:
            continue
        window = flat[max(0, at - 180): at + len(needle)]
        named = re.search(
            r"(?i)\b(?:mayor|commissioner|mr\.|ms\.|mrs\.)\s+([A-Z][A-Za-z'-]+)", window)
        if named:
            return named.group(1).upper(), "minutes"
    if basis == "self_named":
        return speaker, basis
    return speaker, basis if basis in ("automatic", "self_named", "minutes") else "unknown"


def media_dir() -> Path:
    p = Path(get_settings().data_dir) / "media"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = "nutley-boc-research (public meeting records)"
    return s


def download_recording(url: str, dest_dir: Path, sess: requests.Session | None = None) -> Path:
    """Fetch one recording into dest_dir. Raises on failure; the caller records it."""
    sess = sess or _session()
    url = repair_url(url)
    dest_dir.mkdir(parents=True, exist_ok=True)
    if _YT.search(url):
        return _download_youtube(url, dest_dir)
    name = hashlib.sha256(url.encode()).hexdigest()[:16]
    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix not in {".m4a", ".mp3", ".wma", ".wav", ".mp4", ".aac", ".ogg", ".webm"}:
        suffix = ".bin"
    dest = dest_dir / f"{name}{suffix}"
    with sess.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(1 << 16):
                if chunk:
                    f.write(chunk)
    if dest.stat().st_size < 1000:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f"download too small: {url}")
    return dest


def _download_youtube(url: str, dest_dir: Path) -> Path:
    try:
        import yt_dlp
    except ImportError as e:
        raise RuntimeError("yt-dlp is not installed; pip install -r requirements-media.txt") from e
    stem = hashlib.sha256(url.encode()).hexdigest()[:16]
    outtmpl = str(dest_dir / f"{stem}.%(ext)s")
    opts = {"format": "bestaudio/best", "outtmpl": outtmpl, "quiet": True, "noprogress": True,
            "noplaylist": True}
    # yt-dlp enables only deno by default; Node is what this environment and many runners have.
    if shutil.which("deno") is None and shutil.which("node"):
        opts["js_runtimes"] = {"node": {}}
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    found = sorted(dest_dir.glob(f"{stem}.*"))
    if not found:
        raise RuntimeError(f"yt-dlp wrote no file for {url}")
    return found[0]


def to_wav(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", "-vn", str(dest)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not dest.exists():
        raise RuntimeError(f"ffmpeg failed: {proc.stderr[-400:]}")
    return dest


def duration_seconds(path: Path) -> float | None:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True)
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return None


def _whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def choose_backend() -> str | None:
    wanted = (get_settings().transcribe_backend or "auto").lower()
    if wanted == "whisper":
        return "whisper" if _whisper_available() else None
    if wanted == "gemini":
        return "gemini" if get_settings().google_api_key else None
    if _whisper_available():
        return "whisper"
    if get_settings().google_api_key:
        return "gemini"
    return None


_whisper_model = None


def _wav_mono16k(path: Path):
    """Load a 16 kHz mono wav as float32. Passing samples avoids PyAV version mismatches."""
    import wave
    import numpy as np
    with wave.open(str(path), "rb") as w:
        if w.getnchannels() != 1 or w.getframerate() != 16000 or w.getsampwidth() != 2:
            raise RuntimeError(f"expected 16 kHz mono 16-bit wav, got {path}")
        frames = w.readframes(w.getnframes())
    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe_whisper(wav: Path, meeting_date: str | None) -> list[SegmentDraft]:
    global _whisper_model
    from faster_whisper import WhisperModel
    s = get_settings()
    if _whisper_model is None:
        _whisper_model = WhisperModel(s.whisper_model, device="cpu", compute_type="int8")
    segments, _info = _whisper_model.transcribe(_wav_mono16k(wav), vad_filter=True, word_timestamps=False)
    out: list[SegmentDraft] = []
    for seg in segments:
        text = (seg.text or "").strip()
        if not text:
            continue
        speaker, basis = _speaker_from_text(text)
        out.append(SegmentDraft(int(seg.start * 1000), int(seg.end * 1000), text, speaker, basis))
    return out


def _gemini_throttle() -> None:
    rpm = max(1, get_settings().gemini_rpm)
    gap = 60.0 / rpm
    now = time.monotonic()
    wait = gap - (now - getattr(_gemini_throttle, "last", 0.0))
    if wait > 0:
        time.sleep(wait)
    _gemini_throttle.last = time.monotonic()  # type: ignore[attr-defined]


def youtube_watch_url(url: str) -> str:
    """Gemini's YouTube input wants a watch URL, not a youtu.be short link."""
    m = re.search(r"(?:youtu\.be/|v=)([A-Za-z0-9_-]{6,})", url)
    if not m:
        return url
    return f"https://www.youtube.com/watch?v={m.group(1)}"


def _segments_from_gemini_json(raw: str, offset_ms: int) -> list[SegmentDraft]:
    raw = re.sub(r"^```(?:json)?|```$", "", (raw or "").strip(), flags=re.M).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = {"segments": [{"start": "00:00:00", "end": "00:00:00", "speaker": "", "text": raw}]}
    out: list[SegmentDraft] = []
    for seg in data.get("segments") or []:
        text = str(seg.get("text") or "").strip()
        if not text:
            continue
        start = offset_ms + _parse_ts(str(seg.get("start") or "0"))
        end = offset_ms + _parse_ts(str(seg.get("end") or "0"))
        speaker = str(seg.get("speaker") or "").strip()
        basis = "automatic" if speaker else "unknown"
        named, named_basis = _speaker_from_text(text)
        if named_basis == "self_named":
            speaker, basis = named, "self_named"
        out.append(SegmentDraft(start, max(end, start), text, speaker, basis))
    return out


def transcribe_gemini_youtube(url: str, meeting_date: str | None) -> list[SegmentDraft]:
    """Transcribe a public YouTube meeting from its URL. Nothing is downloaded.

    The video is read in windows so a long meeting is not cut off in one reply.
    Calls are spaced by BOC_GEMINI_RPM. Free-tier keys are also limited by Google
    to about 8 hours of YouTube video per day.
    """
    from google import genai
    from google.genai import types
    s = get_settings()
    key = s.google_api_key
    if not key:
        raise RuntimeError("GOOGLE_API_KEY is not set")
    client = genai.Client(api_key=key)
    watch = youtube_watch_url(url)
    piece_s = max(60, s.transcribe_piece_seconds)
    prompt = (
        "Transcribe this Nutley Board of Commissioners meeting video. Return ONLY JSON: "
        '{"segments":[{"start":"HH:MM:SS","end":"HH:MM:SS","speaker":"name or empty",'
        '"text":"verbatim words"}],"window_has_speech":true}. '
        "Times are offsets from the start of THIS window, not the whole video. "
        "Copy the words spoken. Leave speaker empty when you are not sure. "
        "If this window is past the end of the video, return {\"segments\":[],\"window_has_speech\":false}. "
        "Do not include Social Security numbers, home street addresses, or a child's name."
    )
    out: list[SegmentDraft] = []
    empty = 0
    # A meeting recording is not longer than this; stop earlier when a window is past the end.
    for i in range(0, 6 * 3600 // piece_s):
        start_s = i * piece_s
        _gemini_throttle()
        resp = client.models.generate_content(
            model=s.chat_model,
            contents=[
                prompt,
                types.Part(
                    file_data=types.FileData(file_uri=watch),
                    video_metadata=types.VideoMetadata(
                        start_offset=f"{start_s}s", end_offset=f"{start_s + piece_s}s"),
                ),
            ],
        )
        raw = (resp.text or "").strip()
        try:
            payload = json.loads(re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip() or "{}")
        except json.JSONDecodeError:
            payload = {}
        drafts = _segments_from_gemini_json(raw, start_s * 1000)
        if not drafts or payload.get("window_has_speech") is False:
            empty += 1
            if empty >= 2 and out:
                break
            if empty >= 2 and not out and i >= 1:
                break
            continue
        empty = 0
        out.extend(drafts)
    if not out:
        raise RuntimeError(f"Gemini returned no transcript for {watch}")
    return out


def transcribe_gemini(wav: Path, meeting_date: str | None) -> list[SegmentDraft]:
    """Split the wav into short pieces so each request stays inside the model's audio limit."""
    from google import genai
    s = get_settings()
    key = s.google_api_key
    if not key:
        raise RuntimeError("GOOGLE_API_KEY is not set")
    client = genai.Client(api_key=key)
    piece_s = max(60, s.transcribe_piece_seconds)
    work = wav.parent / (wav.stem + "_pieces")
    work.mkdir(exist_ok=True)
    pattern = str(work / "piece_%03d.wav")
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav), "-f", "segment", "-segment_time", str(piece_s),
         "-c", "copy", pattern],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg split failed: {proc.stderr[-300:]}")
    pieces = sorted(work.glob("piece_*.wav"))
    out: list[SegmentDraft] = []
    prompt = (
        "Transcribe this Nutley Board of Commissioners meeting audio. Return ONLY JSON: "
        '{"segments":[{"start":"HH:MM:SS","end":"HH:MM:SS","speaker":"name or empty",'
        '"text":"verbatim words"}]}. Times are offsets from the start of THIS clip. '
        "Copy the words spoken. Leave speaker empty when you are not sure. "
        "Do not include Social Security numbers, home street addresses, or a child's name."
    )
    try:
        for i, piece in enumerate(pieces):
            _gemini_throttle()
            uploaded = client.files.upload(file=str(piece))
            _gemini_throttle()
            resp = client.models.generate_content(model=s.chat_model, contents=[prompt, uploaded])
            out.extend(_segments_from_gemini_json(resp.text or "", i * piece_s * 1000))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return out


def _parse_ts(value: str) -> int:
    parts = [int(p) for p in re.findall(r"\d+", value)]
    if len(parts) == 3:
        h, m, s = parts
    elif len(parts) == 2:
        h, m, s = 0, parts[0], parts[1]
    elif len(parts) == 1:
        h, m, s = 0, 0, parts[0]
    else:
        return 0
    return ((h * 60 + m) * 60 + s) * 1000


def _chunks_for(source_file: str, meeting_date: str | None, segments: list[dict[str, Any]],
                sha: str, url: str = "") -> list[Chunk]:
    s = get_settings()
    chunks: list[Chunk] = []
    buf: list[dict[str, Any]] = []

    def flush() -> None:
        if not buf:
            return
        parts = []
        for seg in buf:
            label = ""
            if seg["speaker"]:
                tag = "confirmed" if seg["speaker_basis"] in ("minutes", "self_named") else "automatic"
                label = f" [{seg['speaker']} ({tag})]"
            parts.append(f"[[p.{seg['seq']}]] [[{seg['timestamp']}]]{label} {seg['text']}")
        text = (f"recording {url}\n" if url else "") + "\n".join(parts)
        chunks.append(Chunk(
            chunk_id=f"{sha[:16]}-{len(chunks):04d}",
            text=text, source_file=source_file,
            page_number=buf[0]["seq"], page_end=buf[-1]["seq"],
            meeting_date=meeting_date or "", document_type=DocumentType.TRANSCRIPT.value,
            section=buf[0]["timestamp"], measure_id=""))
        buf.clear()

    size = 0
    for seg in segments:
        if buf and size >= s.chunk_max_chars:
            flush()
            size = 0
        buf.append(seg)
        size += len(seg["text"]) + 1
    flush()
    return chunks


def store_transcript(conn: sqlite3.Connection, url: str, meeting_date: str | None, kind: str | None,
                     title: str | None, drafts: list[SegmentDraft], backend: str,
                     duration_s: float | None, sha: str) -> str:
    """Write segments, pages, and search chunks. Returns the transcript source_file."""
    init_media_schema(conn)
    init_fts(conn)
    source = source_file_for(url, meeting_date)
    conn.execute("DELETE FROM media_segments WHERE source_file = ?", (source,))
    conn.execute("DELETE FROM pages WHERE source_file = ?", (source,))
    stored: list[dict[str, Any]] = []
    for i, draft in enumerate(drafts, start=1):
        text = redact_transcript(draft.text)
        speaker, basis = draft.speaker, draft.speaker_basis
        speaker, basis = confirm_speaker(conn, meeting_date, text, speaker, basis)
        if not speaker:
            basis = "unknown"
        row = {"seq": i, "start_ms": draft.start_ms, "end_ms": draft.end_ms,
               "timestamp": timestamp_of(draft.start_ms), "speaker": speaker,
               "speaker_basis": basis, "text": text}
        stored.append(row)
        conn.execute(
            "INSERT INTO media_segments (source_file, seq, url, meeting_date, start_ms, end_ms, timestamp,"
            " speaker, speaker_basis, text) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (source, i, url, meeting_date, draft.start_ms, draft.end_ms, row["timestamp"],
             speaker or None, basis, text))
        # The page text is the spoken words. The timestamp travels with the citation, and the
        # search chunk repeats it so a retrieved excerpt shows where in the recording it was said.
        conn.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)",
                     (source, i, text))
    full = "\n".join(r["text"] for r in stored)
    digest = hashlib.sha256(full.encode()).hexdigest()
    conn.execute("DELETE FROM processed_files WHERE source_file = ?", (source,))
    conn.execute(
        "INSERT OR REPLACE INTO processed_files (sha256, source_file, source_url, meeting_date, document_type,"
        " title, page_count, ocr_pages) VALUES (?,?,?,?,?,?,?,0)",
        (digest, source, url, meeting_date, DocumentType.TRANSCRIPT.value,
         title or f"Meeting recording {meeting_date or ''}".strip(), len(stored)))
    index_chunks(conn, source, _chunks_for(source, meeting_date, stored, digest, url))
    conn.execute(
        "INSERT INTO media_recordings (url, meeting_date, kind, title, source_file, status, error, sha256,"
        " duration_s, backend, transcribed_at) VALUES (?,?,?,?,?,'transcribed',NULL,?,?,?,datetime('now')) "
        "ON CONFLICT(url) DO UPDATE SET source_file=excluded.source_file, status='transcribed', error=NULL,"
        " sha256=excluded.sha256, duration_s=excluded.duration_s, backend=excluded.backend,"
        " transcribed_at=excluded.transcribed_at, meeting_date=excluded.meeting_date, kind=excluded.kind,"
        " title=excluded.title",
        (url, meeting_date, kind, title, source, sha, duration_s, backend))
    return source


def _mark(conn: sqlite3.Connection, url: str, meeting_date: str | None, kind: str | None,
          title: str | None, status: str, error: str | None = None) -> None:
    conn.execute(
        "INSERT INTO media_recordings (url, meeting_date, kind, title, status, error) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(url) DO UPDATE SET status=excluded.status, error=excluded.error,"
        " meeting_date=excluded.meeting_date, kind=excluded.kind, title=excluded.title",
        (url, meeting_date, kind, title, status, (error or "")[:500] or None))


def pending_youtube_only(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """YouTube meetings with no audio file, newest first. Already transcribed rows are left out."""
    init_media_schema(conn)
    return conn.execute(
        """
        SELECT m.url, m.meeting_date, m.kind, m.title
        FROM media_links m
        LEFT JOIN media_recordings r ON r.url = m.url
        WHERE (m.url LIKE '%youtu%' OR m.kind = 'video')
          AND NOT EXISTS (
            SELECT 1 FROM media_links a
            WHERE a.meeting_date = m.meeting_date AND a.kind = 'audio')
          AND (r.status IS NULL OR r.status NOT IN ('transcribed', 'skipped_duplicate_video'))
        ORDER BY m.meeting_date DESC, m.url
        """
    ).fetchall()


def youtube_duration_seconds(url: str) -> float | None:
    """Length of a public YouTube video, or None when YouTube will not say."""
    try:
        import yt_dlp
    except ImportError:
        return None
    opts = {"quiet": True, "skip_download": True, "noplaylist": True}
    if shutil.which("deno") is None and shutil.which("node"):
        opts["js_runtimes"] = {"node": {}}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(youtube_watch_url(url), download=False)
        dur = info.get("duration") if isinstance(info, dict) else None
        return float(dur) if dur else None
    except Exception as e:
        log.warning("youtube duration %s: %s", url, e)
        return None


def sync_youtube_only(conn: sqlite3.Connection, *, max_hours: float | None = None,
                      transcribe: Callable[[str, str | None], list[SegmentDraft]] | None = None,
                      duration: Callable[[str], float | None] | None = None) -> dict[str, Any]:
    """Transcribe pending YouTube-only meetings from the public URL, newest first.

    Stops before the next video would push the run past ``max_hours``. A missing duration
    is counted as 2 hours so the free-tier daily cap is not crossed by accident.
    """
    init_media_schema(conn)
    s = get_settings()
    if max_hours is None:
        max_hours = s.youtube_daily_hours
    pending = pending_youtube_only(conn)
    report: dict[str, Any] = {"pending": len(pending), "transcribed": 0, "failed": 0,
                              "hours": 0.0, "stopped_for_budget": False}
    if not pending:
        return report
    if transcribe is None and not s.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY is not set")
    budget = max_hours * 3600 if max_hours else 0
    used = 0.0
    for row in pending:
        url, day, kind, title = row["url"], row["meeting_date"], row["kind"], row["title"]
        seconds = (duration or youtube_duration_seconds)(url)
        counted = seconds if seconds and seconds > 0 else 7200.0
        if budget and used and used + counted > budget:
            report["stopped_for_budget"] = True
            break
        if budget and not used and counted > budget:
            report["stopped_for_budget"] = True
            break
        try:
            drafts = (transcribe or transcribe_gemini_youtube)(url, day)
            if not drafts:
                raise RuntimeError("transcriber returned no segments")
            store_transcript(conn, url, day, kind, title, drafts, "gemini-youtube",
                             seconds, hashlib.sha256(url.encode()).hexdigest())
            conn.commit()
            report["transcribed"] += 1
            used += counted
            report["hours"] = round(used / 3600, 2)
        except Exception as e:
            log.warning("youtube %s: %s", url, e)
            _mark(conn, url, day, kind, title, "failed", str(e))
            conn.commit()
            report["failed"] += 1
            # A missing or rejected key will fail every video. Stop so the run reports that once.
            if "GOOGLE_API_KEY" in str(e) or "API key" in str(e) or "API_KEY_INVALID" in str(e):
                report["error"] = str(e)[:300]
                break
    report["pending_after"] = len(pending_youtube_only(conn))
    return report


def pending_recordings(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Newest meetings first. Audio before video of the same meeting."""
    init_media_schema(conn)
    return conn.execute(
        """
        SELECT m.url, m.meeting_date, m.kind, m.title
        FROM media_links m
        LEFT JOIN media_recordings r ON r.url = m.url
        WHERE r.status IS NULL OR r.status IN ('pending', 'failed', 'skipped_no_backend', 'skipped_duplicate_video')
        ORDER BY m.meeting_date DESC, CASE m.kind WHEN 'audio' THEN 0 ELSE 1 END, m.url
        """
    ).fetchall()


def _meeting_has_audio(conn: sqlite3.Connection, meeting_date: str | None) -> bool:
    if not meeting_date:
        return False
    row = conn.execute(
        "SELECT 1 FROM media_links WHERE meeting_date = ? AND kind = 'audio' LIMIT 1",
        (meeting_date,),
    ).fetchone()
    return bool(row)


def _audio_done(conn: sqlite3.Connection, meeting_date: str | None) -> bool:
    if not meeting_date:
        return False
    row = conn.execute(
        "SELECT 1 FROM media_recordings r JOIN media_links m ON m.url = r.url "
        "WHERE m.meeting_date = ? AND m.kind = 'audio' AND r.status = 'transcribed' LIMIT 1",
        (meeting_date,),
    ).fetchone()
    return bool(row)


def sync_media(conn: sqlite3.Connection, *, download: Callable[..., Path] | None = None,
               transcribe: Transcriber | None = None, limit: int | None = None,
               minutes: float | None = None) -> dict[str, Any]:
    """Transcribe recordings not yet done. One failure does not stop the rest."""
    init_media_schema(conn)
    s = get_settings()
    if limit is None:
        limit = s.transcribe_max_per_run
    if minutes is None:
        minutes = s.transcribe_minutes
    backend = "injected" if transcribe else choose_backend()
    report = {"backend": backend, "transcribed": 0, "failed": 0, "skipped": 0, "considered": 0}
    if backend is None:
        for row in pending_recordings(conn):
            _mark(conn, row["url"], row["meeting_date"], row["kind"], row["title"], "skipped_no_backend",
                  "install faster-whisper (requirements-media.txt) or set GOOGLE_API_KEY")
            report["skipped"] += 1
        conn.commit()
        return report
    started = time.monotonic()
    sess = _session()
    work = media_dir()
    for row in pending_recordings(conn):
        if limit and report["transcribed"] >= limit:
            break
        if minutes and (time.monotonic() - started) / 60 >= minutes:
            break
        report["considered"] += 1
        url, day, kind, title = row["url"], row["meeting_date"], row["kind"], row["title"]
        if (kind == "video" and not s.transcribe_video_with_audio and _audio_done(conn, day)):
            _mark(conn, url, day, kind, title, "skipped_duplicate_video",
                  "audio of this meeting is already transcribed")
            report["skipped"] += 1
            conn.commit()
            continue
        media_path: Path | None = None
        wav_path: Path | None = None
        try:
            # YouTube-only meetings: Gemini can read the public URL, so a blocked download is not required.
            if (transcribe is None and _YT.search(url) and get_settings().google_api_key
                    and not _meeting_has_audio(conn, day)):
                drafts = transcribe_gemini_youtube(url, day)
                if not drafts:
                    raise RuntimeError("transcriber returned no segments")
                store_transcript(conn, url, day, kind, title, drafts, "gemini-youtube", None,
                                 hashlib.sha256(url.encode()).hexdigest())
                report["transcribed"] += 1
                conn.commit()
                continue
            media_path = (download or download_recording)(url, work, sess)
            sha = hashlib.sha256(media_path.read_bytes()).hexdigest()
            wav_path = work / (media_path.stem + ".16k.wav")
            if transcribe is None:
                to_wav(media_path, wav_path)
                dur = duration_seconds(wav_path)
                drafts = (transcribe_whisper if backend == "whisper" else transcribe_gemini)(wav_path, day)
            else:
                dur = None
                drafts = transcribe(media_path, day)
            if not drafts:
                raise RuntimeError("transcriber returned no segments")
            store_transcript(conn, url, day, kind, title, drafts, backend or "injected", dur, sha)
            report["transcribed"] += 1
            conn.commit()
        except Exception as e:
            log.warning("recording %s: %s", url, e)
            _mark(conn, url, day, kind, title, "failed", str(e))
            report["failed"] += 1
            conn.commit()
        finally:
            for p in (media_path, wav_path):
                if p is not None:
                    Path(p).unlink(missing_ok=True)
    return report


def segment_for(source_file: str, page_number: int) -> dict[str, Any] | None:
    from boc_db import run_readonly_select
    try:
        rows = run_readonly_select(
            "SELECT source_file, seq, url, meeting_date, timestamp, speaker, speaker_basis, text "
            "FROM media_segments WHERE source_file = ? AND seq = ?",
            (source_file, page_number))
    except Exception:
        return None
    return rows[0] if rows else None


def status_counts(conn: sqlite3.Connection) -> dict[str, int]:
    init_media_schema(conn)
    links = conn.execute("SELECT COUNT(*) FROM media_links").fetchone()[0]
    rows = {r[0]: r[1] for r in conn.execute("SELECT status, COUNT(*) FROM media_recordings GROUP BY 1")}
    rows["links"] = links
    return rows


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true", help="ignore the per-run recording and minute budget")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--youtube-only", action="store_true",
                    help="transcribe YouTube meetings that have no audio file, newest first, via Gemini")
    ap.add_argument("--max-hours", type=float, default=None,
                    help="YouTube hours for this run; default BOC_YOUTUBE_DAILY_HOURS")
    args = ap.parse_args()
    from boc_db import connect
    conn = connect()
    try:
        if args.status:
            print(json.dumps(status_counts(conn), indent=2))
            return
        if args.youtube_only:
            report = sync_youtube_only(conn, max_hours=args.max_hours)
            print(json.dumps(report, indent=2))
            if report.get("error"):
                raise SystemExit(2)
            return
        report = sync_media(conn, limit=0 if args.all else None, minutes=0 if args.all else None)
        print(json.dumps(report, indent=2))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
