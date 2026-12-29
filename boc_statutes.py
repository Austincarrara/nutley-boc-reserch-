"""Official New Jersey law, ingested from the Legislature's own bulk downloads.

Sources (Office of Legislative Services; regenerated every weekday):

- ``STATUTES-TEXT.zip`` - the complete New Jersey Statutes (N.J.S.A.), every title.
- ``NJCONST-TEXT.zip``  - the 1947 State Constitution with all adopted amendments.
- ``LCTOC-TEXT.zip``    - the Legislative Counsel's Table of Contents: for every section,
  the session laws that enacted, amended or repealed it (the law's own history).

All three are published at https://pub.njleg.state.nj.us/statutes/ .

Each statute section (and each constitutional paragraph) is stored as a one-page
"document" whose ``source_file`` is its citation, e.g. ``N.J.S.A. 10:4-12`` or
``N.J. Const. art. VIII, sec. I, para. 3``. The agent therefore cites law exactly like a
PDF page, and ``verify_citation`` checks every quoted word against the official text.

Re-ingesting is incremental: a bundle whose SHA-256 is unchanged is skipped, and when it
changes only sections whose text changed are rewritten. Each change is logged in
``law_changes`` (added / amended / removed), so the knowledge base also keeps a record of
how the law moved over time.

Relevance tiers decide what is embedded for semantic search (all law is keyword-searchable):
``cited`` (a Board document cites the section), ``chapter_cited`` (same chapter as a cited
section), ``core`` (chapters that govern how a commission-form municipality acts), and
``general`` (everything else).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import logging
import re
import sqlite3
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import requests

from boc_config import get_settings
from boc_db import connect
from boc_models import Chunk
from boc_rag import delete_chunks, init_fts, insert_chunks

log = logging.getLogger("boc_statutes")

OLS_BASE = "https://pub.njleg.state.nj.us/statutes/"
BUNDLES = {"STATUTES": "STATUTES-TEXT.zip", "NJCONST": "NJCONST-TEXT.zip", "LCTOC": "LCTOC-TEXT.zip"}
MEMBERS = {"STATUTES": "STATUTES.TXT", "NJCONST": "NJCONST.TXT", "LCTOC": "LCTOC.TXT"}

STATUTE_SCHEMA = """
CREATE TABLE IF NOT EXISTS law_sources (
    bundle      TEXT PRIMARY KEY,      -- STATUTES | NJCONST | LCTOC | NJAC | LFB_OPINIONS
    url         TEXT NOT NULL,
    sha256      TEXT NOT NULL,         -- of the downloaded zip (NJAC: of all the rule files together)
    version     TEXT,                  -- e.g. 'UPDATED THROUGH P.L.2026, c.90, and J.R.2'
    units       INTEGER NOT NULL,      -- sections / paragraphs / history entries parsed
    fetched_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS law_sections (
    citation      TEXT PRIMARY KEY,    -- 'N.J.S.A. 10:4-12' | 'N.J. Const. art. VIII, sec. I, para. 3'
    corpus        TEXT NOT NULL,       -- NJSA | NJCONST | NJAC (State rules) | LFB (ethics opinions): boc_rules.py
    title_no      TEXT,                -- '10' (statutes, rules) or 'VIII' (constitution article)
    title_name    TEXT,
    chapter       TEXT,                -- '10:4' (statutes) or 'VIII.I' (article.section)
    section       TEXT,                -- '10:4-12' or paragraph number
    heading       TEXT,
    text          TEXT NOT NULL,       -- the official text of the unit, verbatim
    history_note  TEXT,                -- trailing 'L.1975, c.231, s.7; amended ...' line
    text_sha256   TEXT NOT NULL,
    relevance     TEXT NOT NULL DEFAULT 'general',
    version       TEXT,
    updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_law_sections_chapter ON law_sections(chapter);
CREATE INDEX IF NOT EXISTS ix_law_sections_section ON law_sections(section);
CREATE TABLE IF NOT EXISTS law_history (
    entry_id      INTEGER PRIMARY KEY,
    title_no      TEXT,
    first_section TEXT NOT NULL,       -- '1:1-3.1'
    last_section  TEXT NOT NULL,       -- '1:1-3.3' (same as first for a single section)
    origin        TEXT NOT NULL,       -- 'R.S.' (Revised Statutes of 1937) or 'C.' (compiled)
    text          TEXT NOT NULL        -- verbatim entry, e.g. 'R.S. 40:70-2 amended 1948, c.21, s.1; ...'
);
CREATE INDEX IF NOT EXISTS ix_law_history_first ON law_history(first_section);
CREATE TABLE IF NOT EXISTS law_changes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    citation      TEXT NOT NULL,
    change        TEXT NOT NULL,       -- added | amended | removed
    old_text      TEXT,
    new_text      TEXT,
    old_version   TEXT,
    new_version   TEXT,
    detected_at   TEXT NOT NULL
);
"""

# Chapters that govern how a commission-form municipality like Nutley acts. This is only a
# retrieval prior (what to embed and search first); every statement about the law still has
# to quote the official section text. Each entry is checked against the parsed statutes by
# ``check_core_chapters`` (a chapter missing from the official text is reported, not assumed).
CORE_CHAPTERS: dict[str, str] = {
    "10:4": "Open Public Meetings Act",
    "47:1A": "Open Public Records Act",
    "19:44A": "campaign contributions and expenditures reporting; pay-to-play",
    "40:48": "municipal ordinances: general powers",
    "40:49": "municipal ordinances: adoption procedure",
    "40:69A": "Optional Municipal Charter Law (form-of-government comparisons)",
    "40:70": "commission form of government: definitions",
    "40:71": "commission form of government: adoption",
    "40:72": "commission form of government: board of commissioners",
    "40:73": "commission form of government: elections",
    "40:74": "commission form of government: initiative and referendum",
    "40:75": "commission form of government: elections and recall",
    "40:76": "commission form of government: abandonment",
    "40:55D": "Municipal Land Use Law",
    "40A:2": "Local Bond Law",
    "40A:4": "Local Budget Law",
    "40A:5": "Local Fiscal Affairs Law",
    "40A:9": "local officers and employees (incl. Local Government Ethics Law)",
    "40A:10": "local government insurance",
    "40A:11": "Local Public Contracts Law",
    "40A:12": "Local Lands and Buildings Law",
    "40A:12A": "Local Redevelopment and Housing Law",
    "40A:14": "police and fire",
    "40A:20": "Long Term Tax Exemption Law",
    "40A:21": "Five-Year Exemption and Abatement Law",
    "40A:65": "Uniform Shared Services and Consolidation Act",
    "52:27BB": "Local Government Supervision Act (Division of Local Government Services)",
    "52:27D": "Department of Community Affairs (incl. Fair Housing Act)",
    "34:13A": "public employer-employee relations",
}

# Subchapters of the State's rules (N.J.A.C.) that bear on what the Board votes on: budgets, certified funds, audits,
# payments, change orders, unused leave, contracts and bidding, purchasing agents, ethics, remote meetings.
CORE_RULES = ("5:30-3", "5:30-4", "5:30-5", "5:30-6", "5:30-8", "5:30-9A", "5:30-11", "5:30-15", "5:32-4", "5:34-1",
              "5:34-2", "5:34-3", "5:34-4", "5:34-5", "5:34-6", "5:34-7", "5:34-8", "5:34-9", "5:35-1", "5:35-2",
              "5:39-1")

_TITLE = re.compile(r"^TITLE\s+(\d+[A-Z]{0,2})\.?\s+(.+?)\s*$")
_HDR = re.compile(r"^(\d+[A-Z]{0,2}):(\d+[A-Z]{0,3})-(\d+(?:\.\d+)*[a-z]?)\.?(?=\s|$)\s*(.*?)\s*$")
_HIST = re.compile(r"^\s*(?:L\.\s*\d{4}|Amended|amended|Repealed|repealed|Source[:.]?|R\.\s*S\.\s*\d|"
                   r"Derived|Deleted|Supplementing|New\s+section|Formerly)", re.I)


def _norm_text(lines: list[str]) -> str:
    out = [re.sub(r"[ \t]+", " ", ln.replace("\t", " ")).rstrip() for ln in lines]
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out).strip()


@dataclass
class LawUnit:
    citation: str
    corpus: str
    title_no: str
    title_name: str
    chapter: str
    section: str
    heading: str
    text: str
    history_note: str = ""
    version: str = ""                  # when a unit is not of the same date as the rest of its corpus

    @property
    def sha(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()


def _decode(raw: bytes) -> str:
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def parse_statutes(text: str) -> tuple[str, list[LawUnit]]:
    """Split STATUTES.TXT into sections. A section starts at a line that begins (column 0,
    after a blank line) with its number, e.g. '10:4-12.  Matters permitted for exclusion'."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    version = ""
    for ln in lines[:5]:
        m = re.search(r"\((UPDATED[^)]*)\)", ln)
        if m:
            version = re.sub(r"\s+", " ", m.group(1)).strip()
    units: list[LawUnit] = []
    title_no = title_name = ""
    cur: dict | None = None
    prev_blank, prev_hist = True, False

    def flush() -> None:
        if not cur:
            return
        body = cur["lines"]
        # history note = last paragraph if it looks like a session-law history line
        txt = _norm_text(body)
        paras = [p for p in re.split(r"\n\s*\n", txt) if p.strip()]
        hist = paras[-1].strip() if paras and _HIST.match(paras[-1]) and len(paras) > 1 else ""
        units.append(LawUnit(citation=f"N.J.S.A. {cur['section']}", corpus="NJSA", title_no=cur["title_no"],
                             title_name=cur["title_name"], chapter=cur["chapter"], section=cur["section"],
                             heading=cur["heading"], text=txt, history_note=re.sub(r"\s+", " ", hist)))

    for ln in lines:
        mt = _TITLE.match(ln)
        if mt:
            flush()
            cur = None
            title_no, title_name = mt.group(1), re.sub(r"\s+", " ", mt.group(2)).strip()
            prev_blank = True
            continue
        # A header follows a blank line, or directly follows the previous section's indented
        # history note ("\tL.1951 (1stSS), c.344." then "2A:20-8.  Discharge of ...").
        mh = _HDR.match(ln) if (prev_blank or prev_hist) else None
        if mh:
            flush()
            t, ch, sec, heading = mh.groups()
            cur = {"section": f"{t}:{ch}-{sec}", "chapter": f"{t}:{ch}", "heading": heading.strip(" ."),
                   "title_no": t, "title_name": title_name if t == title_no else "", "lines": [ln]}
        elif cur is not None:
            cur["lines"].append(ln)
        prev_blank = not ln.strip()
        prev_hist = bool(ln[:1].isspace() and _HIST.match(ln.strip()) and len(ln.strip()) < 400)
    flush()
    # The same number can appear twice (e.g. a version effective later). Keep both, labelled.
    seen: dict[str, int] = {}
    for u in units:
        n = seen.get(u.citation, 0) + 1
        seen[u.citation] = n
        if n > 1:
            u.citation = f"{u.citation} [version {n}]"
    return version, units


_ART = re.compile(r"^\s*ARTICLE\s+([IVXL]+)\s*$")
_SEC = re.compile(r"^\s*SECTION\s+([IVXL]+)\.?\s*$")
_PARA = re.compile(r"^\s{1,12}(\d{1,2}|l)\s?\.\s+\S")
_CONST_NOTE = re.compile(r"^\s*(?:Article|Section|Paragraph)\b.*\b(?:amended|added|effective|repealed|renumbered)\b", re.I)


def parse_constitution(text: str) -> tuple[str, list[LawUnit]]:
    """Split NJCONST.TXT into Article / Section / Paragraph units."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    version = ""
    m = re.search(r"\((UPDATED[^)]*)\)", "\n".join(lines[:4]))
    if m:
        version = re.sub(r"\s+", " ", m.group(1)).strip()
    units: list[LawUnit] = []
    art = sec = art_name = ""
    want_art_name = False
    cur: dict | None = None

    def flush() -> None:
        if not cur:
            return
        txt = _norm_text(cur["lines"])
        notes = [ln.strip() for ln in txt.split("\n") if _CONST_NOTE.match(ln)]
        where = f"art. {cur['art']}" + (f", sec. {cur['sec']}" if cur["sec"] else "") + f", para. {cur['para']}"
        units.append(LawUnit(citation=f"N.J. Const. {where}", corpus="NJCONST", title_no=cur["art"],
                             title_name=cur["art_name"], chapter=f"{cur['art']}.{cur['sec'] or '-'}",
                             section=cur["para"], heading=f"Article {cur['art']}"
                             + (f", Section {cur['sec']}" if cur["sec"] else "") + f", Paragraph {cur['para']}",
                             text=txt, history_note=" ".join(notes)))

    preamble: list[str] = []
    for ln in lines:
        ma, ms = _ART.match(ln), _SEC.match(ln)
        if ma:
            flush()
            cur = None
            art, sec, want_art_name = ma.group(1), "", True
            continue
        if want_art_name and ln.strip():
            art_name, want_art_name = re.sub(r"\s+", " ", ln.strip()), False
            continue
        if ms:
            flush()
            cur = None
            sec = ms.group(1)
            continue
        mp = _PARA.match(ln)
        if mp and art:
            flush()
            num = "1" if mp.group(1) == "l" else mp.group(1)
            cur = {"art": art, "sec": sec, "para": num, "art_name": art_name, "lines": [ln]}
            continue
        if cur is not None:
            cur["lines"].append(ln)
        elif not art:
            preamble.append(ln)
    flush()
    pre = _norm_text(preamble)
    if pre:
        units.insert(0, LawUnit(citation="N.J. Const. preamble", corpus="NJCONST", title_no="", title_name="Preamble",
                                chapter="preamble", section="", heading="Preamble", text=pre))
    seen: dict[str, int] = {}
    for u in units:
        n = seen.get(u.citation, 0) + 1
        seen[u.citation] = n
        if n > 1:
            u.citation = f"{u.citation} [{n}]"
    return version, units


_LC_ENTRY = re.compile(r"^(R\.\s?S\.|C\.|N\.J\.S\.)\s+(\d+[A-Z]{0,2}:\d+[A-Z]{0,3}-\d+(?:\.\d+)*[a-z]?)"
                       r"(?:\s+(?:to|and|through)\s+(\d+[A-Z]{0,2}:\d+[A-Z]{0,3}-\d+(?:\.\d+)*[a-z]?))?")


def parse_lctoc(text: str) -> tuple[str, list[dict]]:
    """Parse the Legislative Counsel's Table of Contents into per-section history entries."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    version = next((re.sub(r"\s+", " ", ln).strip() for ln in lines if ln.strip()), "")
    entries: list[dict] = []
    title = ""
    cur: dict | None = None
    for ln in lines[1:]:
        mt = re.match(r"^TITLE\s+(\d+[A-Z]{0,2})\.?\s*$", ln.strip())
        if mt:
            title = mt.group(1)
        m = _LC_ENTRY.match(ln)
        if m:
            if cur:
                entries.append(cur)
            cur = {"title_no": title, "origin": m.group(1).replace(" ", ""), "first": m.group(2),
                   "last": m.group(3) or m.group(2), "lines": [ln.strip()]}
        elif cur is not None and ln.startswith(("\t", " ")) and ln.strip():
            cur["lines"].append(ln.strip())
        elif not ln.strip() and cur is not None:
            entries.append(cur)
            cur = None
    if cur:
        entries.append(cur)
    for e in entries:
        e["text"] = " ".join(e.pop("lines"))
    return version, entries


def section_key(section: str) -> tuple:
    """Sort key so ranges like 1:1-3.1 to 1:1-3.3 can be matched to sections."""
    t, rest = section.split(":", 1)
    ch, num = rest.split("-", 1)
    parts = []
    for p in num.split("."):
        m = re.match(r"(\d+)([a-z]?)", p)
        parts.append((int(m.group(1)), m.group(2)) if m else (0, p))
    return (t, ch, tuple(parts))


# ---------------------------------------------------------------------------
# Download + store
# ---------------------------------------------------------------------------

def law_dir() -> Path:
    d = get_settings().data_dir / "law" / "raw"
    d.mkdir(parents=True, exist_ok=True)
    return d


def download_bundle(bundle: str, dest_dir: Path | None = None, session: requests.Session | None = None) -> Path:
    dest_dir = dest_dir or law_dir()
    url = OLS_BASE + BUNDLES[bundle]
    out = dest_dir / BUNDLES[bundle]
    s = session or requests.Session()
    s.headers.setdefault("User-Agent", "nutley-boc-research/1.0 (public records research)")
    with s.get(url, timeout=300, stream=True) as r:
        r.raise_for_status()
        tmp = out.with_suffix(".part")
        with open(tmp, "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
        tmp.replace(out)
    return out


def _zip_member_text(zip_path: Path, member: str) -> str:
    with zipfile.ZipFile(zip_path) as z:
        name = next(n for n in z.namelist() if n.upper() == member.upper())
        if z.getinfo(name).file_size > 400_000_000:
            raise ValueError(f"{name} is implausibly large")
        return _decode(z.read(name))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _law_chunks(u: LawUnit, max_chars: int) -> list[Chunk]:
    """One chunk per section; long sections split at paragraph boundaries (no overlap needed:
    each chunk carries the section's citation in source_file and heading in section)."""
    paras = re.split(r"(\n\s*\n)", u.text)
    pieces: list[str] = []
    buf = ""
    for p in paras:
        if len(buf) + len(p) > max_chars and buf.strip():
            pieces.append(buf.strip())
            buf = ""
        buf += p
    if buf.strip():
        pieces.append(buf.strip())
    # a single huge paragraph: hard split on sentence ends
    out: list[str] = []
    for pc in pieces:
        while len(pc) > max_chars * 1.5:
            cut = pc.rfind(". ", 0, max_chars)
            cut = cut + 1 if cut > max_chars // 2 else max_chars
            out.append(pc[:cut].strip())
            pc = pc[cut:].strip()
        out.append(pc)
    base = hashlib.sha1(u.citation.encode()).hexdigest()[:16]
    return [Chunk(chunk_id=f"law-{base}-{i:04d}", text=t, source_file=u.citation, page_number=1, page_end=1,
                  meeting_date="", document_type="law", section=f"{u.citation} {u.heading}".strip(),
                  measure_id="") for i, t in enumerate(out)]


def _write_unit(conn: sqlite3.Connection, u: LawUnit, version: str, now: str, max_chars: int) -> None:
    conn.execute("INSERT OR REPLACE INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)",
                 (u.citation, 1, u.text))
    delete_chunks(conn, u.citation)
    # The citation and heading (the chunk's section) are indexed with every piece so a search by number finds it.
    insert_chunks(conn, _law_chunks(u, max_chars), embedded=2)
    conn.execute(
        "INSERT INTO law_sections (citation, corpus, title_no, title_name, chapter, section, heading, text,"
        " history_note, text_sha256, version, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(citation) DO UPDATE SET corpus=excluded.corpus, title_no=excluded.title_no,"
        " title_name=excluded.title_name, chapter=excluded.chapter, section=excluded.section,"
        " heading=excluded.heading, text=excluded.text, history_note=excluded.history_note,"
        " text_sha256=excluded.text_sha256, version=excluded.version, updated_at=excluded.updated_at",
        (u.citation, u.corpus, u.title_no, u.title_name, u.chapter, u.section, u.heading, u.text,
         u.history_note, u.sha, u.version or version, now))


def store_units(conn: sqlite3.Connection, corpus: str, version: str, units: list[LawUnit],
                batch: int = 2000) -> dict[str, int]:
    """Incrementally store units of one corpus; log added/amended/removed sections."""
    conn.executescript(STATUTE_SCHEMA)
    init_fts(conn)
    max_chars = get_settings().chunk_max_chars
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    existing = {r[0]: (r[1], r[2], r[3]) for r in conn.execute(
        "SELECT citation, text_sha256, text, version FROM law_sections WHERE corpus = ?", (corpus,))}
    first_load = not existing
    stats = {"added": 0, "amended": 0, "removed": 0, "unchanged": 0}
    pending = 0
    for u in units:
        old = existing.pop(u.citation, None)
        if old and old[0] == u.sha:
            stats["unchanged"] += 1
            continue
        change = "amended" if old else "added"
        stats[change] += 1
        _write_unit(conn, u, version, now, max_chars)
        if not first_load:  # the initial load is a baseline, not a change
            conn.execute("INSERT INTO law_changes (citation, change, old_text, new_text, old_version, new_version,"
                         " detected_at) VALUES (?,?,?,?,?,?,?)",
                         (u.citation, change, old[1] if old else None, u.text, old[2] if old else None, version, now))
        pending += 1
        if pending >= batch:
            conn.commit()
            pending = 0
    for citation, (_, old_text, old_version) in existing.items():
        stats["removed"] += 1
        conn.execute("INSERT INTO law_changes (citation, change, old_text, new_text, old_version, new_version,"
                     " detected_at) VALUES (?,?,?,?,?,?,?)",
                     (citation, "removed", old_text, None, old_version, version, now))
        conn.execute("DELETE FROM law_sections WHERE citation = ?", (citation,))
        delete_chunks(conn, citation)
        conn.execute("DELETE FROM pages WHERE source_file = ?", (citation,))
    conn.commit()
    return stats


def store_history(conn: sqlite3.Connection, entries: list[dict]) -> int:
    conn.executescript(STATUTE_SCHEMA)
    conn.execute("DELETE FROM law_history")
    conn.executemany("INSERT INTO law_history (title_no, first_section, last_section, origin, text) VALUES (?,?,?,?,?)",
                     [(e["title_no"], e["first"], e["last"], e["origin"], e["text"]) for e in entries])
    conn.commit()
    return len(entries)


def history_for(conn: sqlite3.Connection, section: str) -> list[str]:
    """LCTOC entries covering one section (exact entry, or a range that contains it)."""
    out = [r[0] for r in conn.execute("SELECT text FROM law_history WHERE first_section = ?", (section,))]
    try:
        key = section_key(section)
    except (ValueError, AttributeError):
        return out
    chapter = section.split("-")[0]
    for first, last, text in conn.execute(
            "SELECT first_section, last_section, text FROM law_history WHERE first_section != last_section "
            "AND first_section LIKE ?", (chapter + "-%",)):
        try:
            if section_key(first) <= key <= section_key(last) and text not in out:
                out.append(text)
        except (ValueError, AttributeError):
            continue
    return out


def mark_relevance(conn: sqlite3.Connection) -> dict[str, int]:
    """Tier law sections by how directly they bear on the Board, and schedule the useful
    tiers for embedding (chunks.embedded: 2 = keyword-only, 0 = pending embedding)."""
    conn.executescript(STATUTE_SCHEMA)
    conn.execute("UPDATE law_sections SET relevance = 'general'")
    for chap in CORE_CHAPTERS:
        conn.execute("UPDATE law_sections SET relevance = 'core' WHERE corpus = 'NJSA' AND chapter = ?", (chap,))
    has_cites = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'law_citations'").fetchone()
    if has_cites:
        conn.execute("""UPDATE law_sections SET relevance = 'chapter_cited' WHERE corpus = 'NJSA' AND relevance = 'general'
                        AND chapter IN (SELECT DISTINCT substr(title_key, 9) FROM law_citations
                                        WHERE title_key LIKE 'N.J.S.A. %')""")
        conn.execute("""UPDATE law_sections SET relevance = 'cited' WHERE corpus = 'NJSA'
                        AND citation IN (SELECT DISTINCT normalized FROM law_citations)""")
    conn.executemany("UPDATE law_sections SET relevance = 'core' WHERE corpus = 'NJAC' AND section LIKE ?",
                     [(sub + ".%",) for sub in CORE_RULES])
    conn.execute("UPDATE law_sections SET relevance = 'core' WHERE corpus = 'LFB'")
    if has_cites:
        conn.execute("""UPDATE law_sections SET relevance = 'cited' WHERE corpus = 'NJAC'
                        AND citation IN (SELECT DISTINCT normalized FROM law_citations)""")
    # The constitution's local-government and finance articles are always relevant.
    conn.execute("UPDATE law_sections SET relevance = 'core' WHERE corpus = 'NJCONST' "
                 "AND (title_no IN ('IV', 'VIII') OR citation LIKE 'N.J. Const. art. I,%')")
    conn.execute("""UPDATE chunks SET embedded = CASE WHEN embedded = 1 THEN 1 ELSE 0 END
                    WHERE document_type = 'law' AND source_file IN
                    (SELECT citation FROM law_sections WHERE relevance IN ('cited', 'chapter_cited', 'core'))""")
    conn.execute("""UPDATE chunks SET embedded = CASE WHEN embedded = 1 THEN 1 ELSE 0 END
                    WHERE document_type = 'law' AND source_file IN
                    (SELECT citation FROM law_sections WHERE relevance = 'general')""")
    conn.commit()
    return dict(conn.execute("SELECT relevance, COUNT(*) FROM law_sections GROUP BY relevance").fetchall())


def check_core_chapters(conn: sqlite3.Connection) -> dict[str, int]:
    """Sections found per core chapter; 0 means the chapter is not in the official text."""
    return {c: conn.execute("SELECT COUNT(*) FROM law_sections WHERE corpus='NJSA' AND chapter = ?", (c,)).fetchone()[0]
            for c in CORE_CHAPTERS}


def ingest_law(conn: sqlite3.Connection | None = None, download: bool = True, force: bool = False,
               raw_dir: Path | None = None) -> dict[str, object]:
    """Fetch (optionally) and ingest all three bundles. Unchanged bundles are skipped."""
    conn = conn or connect()
    conn.executescript(STATUTE_SCHEMA)
    raw_dir = raw_dir or law_dir()
    report: dict[str, object] = {}
    for bundle in ("STATUTES", "NJCONST", "LCTOC"):
        path = raw_dir / BUNDLES[bundle]
        if download:
            path = download_bundle(bundle, raw_dir)
        if not path.exists():
            report[bundle] = "missing"
            continue
        sha = _sha256(path)
        prev = conn.execute("SELECT sha256 FROM law_sources WHERE bundle = ?", (bundle,)).fetchone()
        if prev and prev[0] == sha and not force:
            report[bundle] = "unchanged"
            continue
        text = _zip_member_text(path, MEMBERS[bundle])
        if bundle == "STATUTES":
            version, units = parse_statutes(text)
            report[bundle] = store_units(conn, "NJSA", version, units)
            n = len(units)
        elif bundle == "NJCONST":
            version, units = parse_constitution(text)
            report[bundle] = store_units(conn, "NJCONST", version, units)
            n = len(units)
        else:
            version, entries = parse_lctoc(text)
            n = store_history(conn, entries)
            report[bundle] = {"entries": n}
        conn.execute("INSERT OR REPLACE INTO law_sources VALUES (?,?,?,?,?,?)",
                     (bundle, OLS_BASE + BUNDLES[bundle], sha, version, n,
                      dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
        conn.commit()
    report["relevance"] = mark_relevance(conn)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-download", action="store_true", help="use the zips already in data/law/raw")
    ap.add_argument("--force", action="store_true", help="re-parse even if a bundle is unchanged")
    ap.add_argument("--check", action="store_true", help="report sections per core chapter")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = connect()
    if args.check:
        print(json.dumps(check_core_chapters(conn), indent=1))
        return
    print(json.dumps(ingest_law(conn, download=not args.no_download, force=args.force), indent=1, default=str))


if __name__ == "__main__":
    main()
