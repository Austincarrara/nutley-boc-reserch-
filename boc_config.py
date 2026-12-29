"""Central configuration for the Nutley BoC research agent.

All settings can be overridden with environment variables prefixed ``BOC_``
(e.g. ``BOC_CHAT_MODEL``). The Gemini key is read only from ``GOOGLE_API_KEY``
and is never written to disk or logs.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Runtime settings. Paths are relative to the project root unless absolute."""

    model_config = SettingsConfigDict(env_prefix="BOC_", extra="ignore")

    data_dir: Path = PROJECT_ROOT / "data"
    sqlite_path: Path = PROJECT_ROOT / "data" / "boc.sqlite3"
    chroma_dir: Path = PROJECT_ROOT / "data" / "chroma"
    pdf_dir: Path = PROJECT_ROOT / "data" / "pdfs"
    media_dir: Path = PROJECT_ROOT / "data" / "media"
    lessons_path: Path = PROJECT_ROOT / "agent_lessons.json"

    # gemini-2.5-flash is deprecated and auto-routed by Google to 3.5-flash-lite.
    chat_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    collection_name: str = "nutley_boc"

    # Chunking
    chunk_max_chars: int = 3500
    chunk_overlap_chars: int = 300

    # Retrieval / agent. Generous defaults so a question can pull the records it needs;
    # lower them with BOC_RAG_TOP_K, BOC_MAX_SQL_ROWS, BOC_MAX_RETRIES if a run must stay small.
    # 0 = no cap. A positive value is a ceiling the owner can set if a run must stay small.
    rag_top_k: int = 80
    max_sql_rows: int = 0
    max_retries: int = 4
    max_sql_queries: int = 24          # LLM-written SELECT statements per question
    lessons_limit: int = 0             # 0 = every lesson
    row_pages_limit: int = 0           # 0 = every page an SQL row cites
    evidence_sql_rows: int = 0         # 0 = every row of each query
    fts_query_terms: int = 0           # 0 = every keyword-search term
    page_excerpt_chars: int = 0        # 0 = the whole cited page
    name_match_limit: int = 0          # 0 = every matching vendor / giver / firm key

    # OCR fallback: pages with fewer than this many extractable characters are OCR'd.
    ocr_min_chars: int = 50
    ocr_dpi: int = 300
    ocr_workers: int = 0          # 0 = one per CPU; bulk ingestion sets 1 per worker process
    grid_dpi: int = 200

    # Free-tier throttle (requests per minute) for Gemini calls. Kept so the free tier does not block
    # the key; raise BOC_GEMINI_RPM on a paid plan.
    gemini_rpm: int = Field(default=10, ge=1)
    # Embedding budget per sync run. 0 = no cap (embed every pending chunk). A positive value is a
    # rate-limit / job-time safety: set BOC_EMBED_MAX_PER_RUN and BOC_EMBED_MINUTES if a run must stop early.
    embed_max_per_run: int = Field(default=0, ge=0)
    embed_minutes: float = Field(default=0.0, ge=0)

    # Coverage of public records. True / 0 = pull everything the Township posts.
    fetch_drawings: bool = True                 # Planning Board and other-board plan sets and drawings
    fetch_board_attachments: bool = True        # other boards' property-application papers
    sync_all_years: bool = True                 # weekly sync re-scans every portal year, not only this year and last
    refresh_days: int = Field(default=0, ge=0)  # 0 = re-check every downloaded file for a replacement at the same URL
    news_all_pages: bool = True                 # walk every Township news listing page on each sync
    news_recheck_all: bool = True               # re-fetch every stored news post, so a later edit is picked up

    # Meeting recordings. 0 = no cap. The weekly workflow sets a budget so one run finishes;
    # a local backfill leaves these at 0. Backend: auto (whisper if installed, else Gemini), whisper, or gemini.
    transcribe_backend: str = "auto"
    whisper_model: str = "base"
    transcribe_max_per_run: int = Field(default=0, ge=0)
    transcribe_minutes: float = Field(default=0.0, ge=0)
    transcribe_piece_seconds: int = Field(default=480, ge=60)  # Gemini audio clip length
    transcribe_video_with_audio: bool = False  # skip a meeting's video once its audio is transcribed
    # Gemini free tier allows about 8 hours of YouTube video per day. Stay under that.
    youtube_daily_hours: float = Field(default=7.0, ge=0)

    @property
    def google_api_key(self) -> str | None:
        """Read the key from the environment at call time; never cache it on disk."""
        return os.environ.get("GOOGLE_API_KEY") or None

    def ensure_dirs(self) -> None:
        for p in (self.data_dir, self.chroma_dir, self.pdf_dir, self.media_dir):
            Path(p).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
