"""Document retrieval layer: logical chunking, ChromaDB vectors, and SQLite FTS5 keywords.

* **Chunking follows document structure**: one chunk per resolution or ordinance (split
  further at paragraph boundaries if long), per agenda section/item, and at speaker-turn
  boundaries for transcripts. Chunks embed ``[[p.N]]`` markers wherever the physical PDF
  page changes, so a quote can always be cited to its exact page.
* **Two retrievers**: FTS5/BM25 over chunks (always available, no API key needed) and
  Chroma with Gemini embeddings (used when ``GOOGLE_API_KEY`` is set). Results are merged
  with reciprocal-rank fusion.
"""

from __future__ import annotations

import logging
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from boc_config import get_settings
from boc_db import connect, readonly_conn
from boc_models import Chunk, DocumentType, ExtractedDocument

log = logging.getLogger(__name__)

FTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id      TEXT PRIMARY KEY,
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    page_end      INTEGER NOT NULL,
    meeting_date  TEXT,
    document_type TEXT NOT NULL,
    section       TEXT,
    measure_id    TEXT,
    text          TEXT NOT NULL,
    embedded      INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_chunks_source ON chunks(source_file);
-- ids of chunks removed by a re-chunk, still to be deleted from the vector store
CREATE TABLE IF NOT EXISTS chunk_tombstones (chunk_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS fts_state (key TEXT PRIMARY KEY, value TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text, chunk_id UNINDEXED, tokenize = 'porter unicode61'
);
"""

_SPEAKER_LINE = re.compile(r"^(?:MADAM CLERK|MAYOR [A-Z'-]+|COMMISSIONER [A-Z'-]+|M[RS]S?\.? [A-Z'-]+|"
                           r"ATTORNEY [A-Z'-]+|UNIDENTIFIED|THE CLERK)\s*:")
_AGENDA_BREAK = re.compile(r"^(?:[A-Z][A-Z ()'/&,.-]{3,}:\s*(\([^)]*\))?\s*$|No\.?\s*\d{1,3}\s*-\s*\d{2}\b|ORDINANCE\s+NO\.?\s*\d+)")


@dataclass
class _Line:
    page: int
    text: str
    measure: str
    hard_break: bool   # start a new chunk before this line


def _lines(doc: ExtractedDocument, page_measure: dict[int, str]) -> list[_Line]:
    dtype = doc.meta.document_type
    out: list[_Line] = []
    prev_measure = None
    for p in doc.pages:
        measure = page_measure.get(p.page_number, "")
        for i, ln in enumerate(p.text.splitlines()):
            brk = False
            if dtype in (DocumentType.RESOLUTION, DocumentType.ORDINANCE) and i == 0 and measure != prev_measure:
                brk = True
            elif dtype == DocumentType.AGENDA and _AGENDA_BREAK.match(ln.strip()):
                brk = True
            elif dtype == DocumentType.FINANCIAL and i == 0:  # each audit exhibit / budget sheet is a page
                brk = True
            out.append(_Line(p.page_number, ln, measure, brk))
        prev_measure = measure
    return out


def build_chunks(doc: ExtractedDocument, page_measure: dict[int, str] | None = None) -> list[Chunk]:
    """Split a document into logical chunks with inline page markers."""
    s = get_settings()
    page_measure = page_measure or {}
    lines = _lines(doc, page_measure)
    transcript = doc.meta.document_type == DocumentType.MINUTES
    chunks: list[Chunk] = []
    buf: list[_Line] = []

    def soft_ok(ln: _Line) -> bool:
        # Where a size-driven split is allowed: speaker turns in transcripts, blank-ish
        # paragraph starts (WHEREAS / BE IT / Section) elsewhere.
        if transcript:
            return bool(_SPEAKER_LINE.match(ln.text))
        return bool(re.match(r"^(WHEREAS|NOW,? THEREFORE|BE IT|Section \d|SECTION \d|\d+\.)", ln.text.strip()))

    def flush() -> None:
        if not buf:
            return
        parts: list[str] = []
        cur_page = None
        for ln in buf:
            if ln.page != cur_page:
                parts.append(f"[[p.{ln.page}]]")
                cur_page = ln.page
            parts.append(ln.text)
        text = "\n".join(parts).strip()
        if len(re.sub(r"\[\[p\.\d+\]\]|\s", "", text)) >= 40:
            measures = [ln.measure for ln in buf if ln.measure]
            section = re.sub(r"\s+", " ", next((ln.text for ln in buf if ln.text.strip()), ""))[:120]
            chunks.append(Chunk(
                chunk_id=f"{doc.sha256[:16]}-{len(chunks):04d}",
                text=text, source_file=doc.meta.source_file,
                page_number=buf[0].page, page_end=buf[-1].page,
                meeting_date=doc.meta.meeting_date.isoformat() if doc.meta.meeting_date else "",
                document_type=doc.meta.document_type.value, section=section,
                measure_id=measures[0] if measures else ""))
        buf.clear()

    size = 0
    for ln in lines:
        if ln.hard_break and buf:
            flush()
            size = 0
        elif size >= s.chunk_max_chars and soft_ok(ln):
            # carry a little context (the previous speaker turn / paragraph tail) forward
            tail = buf[-3:] if transcript else buf[-2:]
            flush()
            buf.extend(tail)
            size = sum(len(t.text) for t in tail)
        elif size >= 2 * s.chunk_max_chars:  # hard ceiling when no natural boundary appears
            flush()
            size = 0
        buf.append(ln)
        size += len(ln.text) + 1
    flush()
    return chunks


# ---------------------------------------------------------------------------
# Keyword index (FTS5) — always available
# ---------------------------------------------------------------------------

_PAGE_MARK = re.compile(r"\[\[p\.\d+\]\]|\[\[\d{2}:\d{2}:\d{2}\]\]")


def fts_text(document_type: str, section: str | None, text: str) -> str:
    """What the keyword index stores for a chunk: a statute carries its citation and heading so a search
    by number finds it; a document drops the [[p.N]] page markers."""
    if document_type == "law":
        return f"{section or ''}\n{text}"
    return _PAGE_MARK.sub(" ", text)


def init_fts(conn: sqlite3.Connection) -> None:
    conn.executescript(FTS_SCHEMA)
    if not conn.execute("SELECT 1 FROM fts_state WHERE key = 'rowid_aligned'").fetchone():
        rebuild_fts(conn)


def rebuild_fts(conn: sqlite3.Connection) -> int:
    """Rebuild the keyword index from the chunks table, with chunks_fts.rowid = chunks.rowid.

    The index has no key on chunk_id, so deleting a file's entries by chunk_id scans the whole index once
    per chunk (hours for a full re-chunk). With the rowids aligned, a file's entries go by rowid."""
    conn.execute("DROP TABLE IF EXISTS chunks_fts")
    conn.execute("CREATE VIRTUAL TABLE chunks_fts USING fts5(text, chunk_id UNINDEXED, tokenize = 'porter unicode61')")
    rows = conn.execute("SELECT rowid, document_type, section, text, chunk_id FROM chunks").fetchall()
    conn.executemany("INSERT INTO chunks_fts (rowid, text, chunk_id) VALUES (?,?,?)",
                     [(r[0], fts_text(r[1], r[2], r[3]), r[4]) for r in rows])
    conn.execute("INSERT OR REPLACE INTO fts_state (key, value) VALUES ('rowid_aligned', '1')")
    return len(rows)


def delete_chunks(conn: sqlite3.Connection, source_file: str) -> list[str]:
    """Remove a file's chunks from the table and the keyword index. Returns the removed chunk ids.
    Every deletion goes through here so the two tables never drift apart."""
    rows = conn.execute("SELECT rowid, chunk_id FROM chunks WHERE source_file = ?", (source_file,)).fetchall()
    if rows:
        conn.executemany("DELETE FROM chunks_fts WHERE rowid = ?", [(r[0],) for r in rows])
        conn.execute("DELETE FROM chunks WHERE source_file = ?", (source_file,))
    return [r[1] for r in rows]


def insert_chunks(conn: sqlite3.Connection, chunks: list[Chunk], embedded: int = 0) -> None:
    """Insert chunks and their keyword-index rows under the same rowid."""
    for c in chunks:
        cur = conn.execute(
            "INSERT INTO chunks (chunk_id, source_file, page_number, page_end, meeting_date, document_type, section,"
            " measure_id, text, embedded) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (c.chunk_id, c.source_file, c.page_number, c.page_end, c.meeting_date or None, c.document_type,
             c.section, None if c.document_type == "law" else c.measure_id, c.text, embedded))
        conn.execute("INSERT INTO chunks_fts (rowid, text, chunk_id) VALUES (?,?,?)",
                     (cur.lastrowid, fts_text(c.document_type, c.section, c.text), c.chunk_id))


def index_chunks(conn: sqlite3.Connection, source_file: str, chunks: list[Chunk]) -> None:
    """Replace a file's chunks. Ids that disappear are queued for removal from the vector store."""
    init_fts(conn)
    if len({c.chunk_id for c in chunks}) != len(chunks):
        raise ValueError(f"duplicate chunk ids for {source_file}")
    new_ids = {c.chunk_id for c in chunks}
    conn.executemany("INSERT OR IGNORE INTO chunk_tombstones (chunk_id) VALUES (?)",
                     [(c,) for c in delete_chunks(conn, source_file) if c not in new_ids])
    insert_chunks(conn, chunks)


def _fts_query(q: str) -> str:
    """Turn free text into a safe FTS5 OR-query of quoted terms (numbers kept intact)."""
    toks = re.findall(r"\d+(?:[-:.]\d+)*[a-z]?|[A-Za-z][A-Za-z'-]{2,}", q)
    stop = {"the", "and", "for", "what", "when", "which", "who", "how", "did", "does", "was", "were", "with",
            "that", "this", "from", "about", "many", "much", "there", "their", "have", "has", "any", "all"}
    toks = [t for t in toks if t.lower() not in stop]
    n = get_settings().fts_query_terms
    return " OR ".join(f'"{t}"' for t in (toks[:n] if n else toks)) or '""'


def keyword_search(query: str, k: int | None = None, where: dict[str, str] | None = None,
                   path: Path | None = None, exclude_types: tuple[str, ...] = ()) -> list[tuple[Chunk, float]]:
    if k is None:
        k = get_settings().rag_top_k
    conn = readonly_conn(path)
    try:
        sql = ("SELECT c.*, bm25(chunks_fts) AS score FROM chunks_fts JOIN chunks c USING (chunk_id) "
               "WHERE chunks_fts MATCH ?")
        params: list = [_fts_query(query)]
        for col, val in (where or {}).items():
            if col in ("document_type", "meeting_date", "source_file", "measure_id"):
                sql += f" AND c.{col} = ?"
                params.append(val)
        if exclude_types:
            sql += " AND c.document_type NOT IN (%s)" % ",".join("?" * len(exclude_types))
            params.extend(exclude_types)
        sql += " ORDER BY score"
        if k:
            sql += " LIMIT ?"
            params.append(k)
        try:
            rows = conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            return []
        return [(Chunk(chunk_id=r["chunk_id"], text=r["text"], source_file=r["source_file"],
                       page_number=r["page_number"], page_end=r["page_end"], meeting_date=r["meeting_date"] or "",
                       document_type=r["document_type"], section=r["section"] or "",
                       measure_id=r["measure_id"] or ""), -float(r["score"])) for r in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Vector store (Chroma + Gemini embeddings) — used when a key is available
# ---------------------------------------------------------------------------

class VectorStore:
    """Thin wrapper over langchain-chroma with Gemini embeddings and free-tier throttling."""

    def __init__(self) -> None:
        s = get_settings()
        if not s.google_api_key:
            raise RuntimeError("GOOGLE_API_KEY is not set; vector search is unavailable.")
        from langchain_chroma import Chroma
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        self._emb = GoogleGenerativeAIEmbeddings(model=f"models/{s.embedding_model}")
        self._db = Chroma(collection_name=s.collection_name, embedding_function=self._emb,
                          persist_directory=str(s.chroma_dir))
        self._min_interval = 60.0 / s.gemini_rpm
        self._last = 0.0

    def _throttle(self) -> None:
        wait = self._min_interval - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def add(self, chunks: list[Chunk], batch: int = 64) -> int:
        n = 0
        for i in range(0, len(chunks), batch):
            part = chunks[i:i + batch]
            self._throttle()
            self._db.add_texts(
                texts=[c.text for c in part], ids=[c.chunk_id for c in part],  # same id -> upsert, never a dup
                metadatas=[{"chunk_id": c.chunk_id, "source_file": c.source_file, "page_number": c.page_number,
                            "page_end": c.page_end,
                            "meeting_date": c.meeting_date, "document_type": c.document_type,
                            "section": c.section, "measure_id": c.measure_id} for c in part])
            n += len(part)
        return n

    def delete(self, ids: list[str], batch: int = 500) -> None:
        """Remove vectors by chunk id (no embedding call needed)."""
        for i in range(0, len(ids), batch):
            self._db.delete(ids=ids[i:i + batch])

    def search(self, query: str, k: int | None = None, where: dict[str, str] | None = None,
               exclude_types: tuple[str, ...] = ()) -> list[tuple[Chunk, float]]:
        if k is None:
            k = get_settings().rag_top_k
        k = k or 5000
        self._throttle()
        conds: list[dict] = [{col: val} for col, val in (where or {}).items()]
        if exclude_types:
            conds.append({"document_type": {"$nin": list(exclude_types)}})
        flt = None if not conds else conds[0] if len(conds) == 1 else {"$and": conds}
        res = self._db.similarity_search_with_relevance_scores(query, k=k, filter=flt)
        out = []
        for d, score in res:
            m = d.metadata
            out.append((Chunk(chunk_id=str(m.get("chunk_id", "")), text=d.page_content,
                              source_file=m["source_file"], page_number=int(m["page_number"]),
                              page_end=int(m.get("page_end", m["page_number"])),
                              meeting_date=m.get("meeting_date", ""), document_type=m["document_type"],
                              section=m.get("section", ""), measure_id=m.get("measure_id", "")), float(score)))
        return out


_VS: VectorStore | None = None


def vector_store() -> VectorStore | None:
    global _VS
    if _VS is None and get_settings().google_api_key:
        try:
            _VS = VectorStore()
        except Exception as e:  # missing key / package / network: fall back to keyword search
            log.warning("vector store unavailable: %s", e)
    return _VS


_RATE_LIMITED = ("429", "RESOURCE_EXHAUSTED", "quota", "rate limit", "Rate limit")


def embed_pending(limit: int | None = None, minutes: float | None = None, batch: int = 64,
                  backoff_s: float = 60.0) -> int:
    """Embed chunks not yet in Chroma: resumable (each batch is marked as it lands; ids make re-adding an
    upsert), Township records before statutes, newest first. A per-run budget of chunks and minutes applies
    only when BOC_EMBED_MAX_PER_RUN or BOC_EMBED_MINUTES is set above 0 (0 = no cap).
    A rate-limit error waits and retries twice, then stops the pass; the next sync carries on from there.
    Never raises: a failed embedding pass must not fail the sync."""
    s = get_settings()
    vs = vector_store()
    if not vs:
        return 0
    limit = s.embed_max_per_run if limit is None else limit
    mins = s.embed_minutes if minutes is None else minutes
    deadline = time.time() + 60.0 * mins if mins else None
    conn = connect()
    init_fts(conn)
    done = 0
    try:
        gone = [r[0] for r in conn.execute("SELECT chunk_id FROM chunk_tombstones")]
        if gone:  # chunks a re-chunk removed: drop their vectors so search never cites text that no longer exists
            vs.delete(gone)
            conn.executemany("DELETE FROM chunk_tombstones WHERE chunk_id = ?", [(c,) for c in gone])
            conn.commit()
        rows = conn.execute("SELECT * FROM chunks WHERE embedded = 0 ORDER BY document_type = 'law', "
                            "meeting_date DESC" + (f" LIMIT {int(limit)}" if limit else "")).fetchall()
        chunks = [Chunk(chunk_id=r["chunk_id"], text=r["text"], source_file=r["source_file"],
                        page_number=r["page_number"], page_end=r["page_end"], meeting_date=r["meeting_date"] or "",
                        document_type=r["document_type"], section=r["section"] or "", measure_id=r["measure_id"] or "")
                  for r in rows]
        for i in range(0, len(chunks), batch):
            if deadline is not None and time.time() > deadline:
                log.warning("embedding time budget reached after %d chunks; the next sync continues", done)
                break
            part = chunks[i:i + batch]
            for attempt in range(3):
                try:
                    vs.add(part, batch=batch)
                    break
                except Exception as e:
                    if attempt < 2 and any(k in str(e) for k in _RATE_LIMITED):
                        log.warning("embedding rate-limited (%s); waiting %.0fs", str(e)[:120], backoff_s * (attempt + 1))
                        time.sleep(backoff_s * (attempt + 1))
                        continue
                    raise
            conn.executemany("UPDATE chunks SET embedded = 1 WHERE chunk_id = ?", [(c.chunk_id,) for c in part])
            conn.commit()
            done += len(part)
    except Exception as e:
        log.warning("embedding stopped after %d chunks: %s", done, str(e)[:300])
    finally:
        conn.close()
    return done


def hybrid_search(query: str, k: int | None = None, where: dict[str, str] | None = None,
                  exclude_types: tuple[str, ...] = ()) -> list[Chunk]:
    """Reciprocal-rank fusion of keyword and (when available) vector results."""
    if k is None:
        k = get_settings().rag_top_k
    ranked: dict[str, tuple[float, Chunk]] = {}
    wide = (k * 2) if k else 0
    lists = [keyword_search(query, k=wide, where=where, exclude_types=exclude_types)]
    vs = vector_store()
    if vs:
        try:
            lists.append(vs.search(query, k=wide or 5000, where=where, exclude_types=exclude_types))
        except Exception as e:
            log.warning("vector search failed, using keyword results only: %s", e)
    for results in lists:
        for rank, (c, _) in enumerate(results):
            key = c.chunk_id or f"{c.source_file}:{c.page_number}:{hash(c.text)}"
            prev = ranked.get(key, (0.0, c))[0]
            ranked[key] = (prev + 1.0 / (60 + rank), c)
    ranked_chunks = [c for _, c in sorted(ranked.values(), key=lambda x: -x[0])]
    return ranked_chunks[:k] if k else ranked_chunks
