"""Statute citations: find every New Jersey law the Board's documents rely on.

The documents themselves are the best index of which laws govern the Board's actions
(e.g. "N.J.S.A. 40A:11-5(1)(a)(i)" on a professional-services award, or "Chapter 231,
P.L. 1975" in every Sunshine notice). Each citation is stored with its page and a
verbatim quote so the agent can answer "which law authorised X?" with evidence.

The statute text itself is ingested separately (``document_type = 'law'``) from official
sources; the agent never paraphrases a statute from memory.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from boc_models import PageText

LAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS law_citations (
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    meeting_date  TEXT,
    measure_id    TEXT,
    citation      TEXT NOT NULL,       -- as written
    normalized    TEXT NOT NULL,       -- e.g. 'N.J.S.A. 40A:11-5'
    title_key     TEXT NOT NULL,       -- e.g. 'N.J.S.A. 40A:11' (statute chapter)
    quote         TEXT NOT NULL,
    PRIMARY KEY (source_file, page_number, normalized, quote)
);
CREATE INDEX IF NOT EXISTS ix_law_norm ON law_citations(normalized);
CREATE INDEX IF NOT EXISTS ix_law_title ON law_citations(title_key);
"""

# Common statutes that are named rather than numbered.
NAMED_LAWS = {
    r"open public meetings? act|sunshine law|chapter\s*231,?\s*p\.?\s*l\.?\s*1975": "N.J.S.A. 10:4-6 (Open Public Meetings Act)",
    r"local public contracts? law": "N.J.S.A. 40A:11-1 (Local Public Contracts Law)",
    r"open public records act|\bopra\b": "N.J.S.A. 47:1A-1 (Open Public Records Act)",
    r"local budget law": "N.J.S.A. 40A:4-1 (Local Budget Law)",
    r"local bond law": "N.J.S.A. 40A:2-1 (Local Bond Law)",
    r"municipal land use law|\bmlul\b": "N.J.S.A. 40:55D-1 (Municipal Land Use Law)",
    r"local government ethics law": "N.J.S.A. 40A:9-22.1 (Local Government Ethics Law)",
    r"local redevelopment and housing law": "N.J.S.A. 40A:12A-1 (Local Redevelopment and Housing Law)",
    r"walsh act": "N.J.S.A. 40:70-1 (Walsh Act, commission form of government)",
    r"pay[- ]to[- ]play": "N.J.S.A. 19:44A-20.4 (Pay-to-Play)",
    r"fair and open process": "N.J.S.A. 19:44A-20.7 (Fair and Open Process)",
}

# Whitespace is tolerated inside a citation because text layers and OCR split tokens
# ("40 A: 11-5", "52: 27BB-10", "40A:1 1-15"). The citation is still stored as written.
_NJSA = re.compile(
    r"N\.?\s*J\.?\s*S\.?\s*A\.?\s*(\d{1,2}\s?[A-Z]{0,2})\s*:\s*"
    r"(\d+(?:\s\d)?\s?[A-Z]{0,2}(?:\s*[-–]\s*\d+(?:\.\d+)?[A-Za-z]?)?)"
    r"((?:\s*\(\s*[0-9a-zA-Z]{1,4}\s*\))*)"
)
_NJAC = re.compile(r"N\.?\s*J\.?\s*A\.?\s*C\.?\s*(\d{1,2}[A-Z]?)\s*:\s*(\d+[A-Z]?(?:[-–]\s*\d+(?:\.\d+)?)?)")
_PL = re.compile(r"P\.\s*L\.?\s*,?\s*(\d{4})\s*,?\s*c(?:hapter|\.)?\s*\.?\s*(\d+)", re.I)


@dataclass
class LawCitation:
    page_number: int
    citation: str
    normalized: str
    title_key: str
    quote: str


def _quote(text: str, start: int, end: int, width: int = 160) -> str:
    a = max(0, text.rfind("\n", 0, max(0, start - width)) + 1, start - width)
    b = min(len(text), end + width)
    return re.sub(r"\s+", " ", text[a:b]).strip()


def extract_citations(pages: list[PageText]) -> list[LawCitation]:
    out: list[LawCitation] = []
    for p in pages:
        t = p.text
        for m in _NJSA.finditer(t):
            title = re.sub(r"\s+", "", m.group(1)).upper()
            sect = re.sub(r"\s+", "", m.group(2)).replace("–", "-")
            norm = f"N.J.S.A. {title}:{sect}"
            chap = sect.split("-")[0]
            out.append(LawCitation(p.page_number, m.group(0).strip(), norm, f"N.J.S.A. {title}:{chap}",
                                   _quote(t, m.start(), m.end())))
        for m in _NJAC.finditer(t):
            title, sect = m.group(1).upper(), re.sub(r"\s+", "", m.group(2)).replace("–", "-")
            out.append(LawCitation(p.page_number, m.group(0).strip(), f"N.J.A.C. {title}:{sect}",
                                   f"N.J.A.C. {title}:{sect.split('-')[0]}", _quote(t, m.start(), m.end())))
        for m in _PL.finditer(t):
            norm = f"P.L.{m.group(1)}, c.{m.group(2)}"
            out.append(LawCitation(p.page_number, m.group(0).strip(), norm, norm, _quote(t, m.start(), m.end())))
        for rx, norm in NAMED_LAWS.items():
            for m in re.finditer(rx, t, re.I):
                out.append(LawCitation(p.page_number, m.group(0).strip(), norm, norm.split(" (")[0],
                                       _quote(t, m.start(), m.end())))
                break  # one per law per page is enough
    return out


def store_citations(conn: sqlite3.Connection, source_file: str, meeting_date: str | None,
                    cites: list[LawCitation], page_measure: dict[int, str]) -> int:
    conn.executescript(LAW_SCHEMA)
    conn.execute("DELETE FROM law_citations WHERE source_file = ?", (source_file,))
    conn.executemany(
        "INSERT OR IGNORE INTO law_citations VALUES (?,?,?,?,?,?,?,?)",
        [(source_file, c.page_number, meeting_date, page_measure.get(c.page_number), c.citation,
          c.normalized, c.title_key, c.quote) for c in cites])
    return len(cites)
