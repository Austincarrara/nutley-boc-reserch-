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
    lessons_path: Path = PROJECT_ROOT / "agent_lessons.json"

    # gemini-2.5-flash is deprecated and auto-routed by Google to 3.5-flash-lite.
    chat_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    collection_name: str = "nutley_boc"

    # Chunking
    chunk_max_chars: int = 3500
    chunk_overlap_chars: int = 300

    # Retrieval / agent
    rag_top_k: int = 8
    max_sql_rows: int = 200
    max_retries: int = 1

    # OCR fallback: pages with fewer than this many extractable characters are OCR'd.
    ocr_min_chars: int = 50
    ocr_dpi: int = 300
    ocr_workers: int = 0          # 0 = one per CPU; bulk ingestion sets 1 per worker process
    grid_dpi: int = 200

    # Free-tier throttle (requests per minute) for Gemini calls.
    gemini_rpm: int = Field(default=10, ge=1)
    # Embedding budget per sync run: the first full pass (~31,000 chunks) is spread over several weekly
    # runs instead of one run that hits the free tier's per-minute/per-day limits or the job's time limit.
    embed_max_per_run: int = Field(default=4000, ge=0)
    embed_minutes: float = Field(default=120.0, ge=0)

    @property
    def google_api_key(self) -> str | None:
        """Read the key from the environment at call time; never cache it on disk."""
        return os.environ.get("GOOGLE_API_KEY") or None

    def ensure_dirs(self) -> None:
        for p in (self.data_dir, self.chroma_dir, self.pdf_dir):
            Path(p).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
