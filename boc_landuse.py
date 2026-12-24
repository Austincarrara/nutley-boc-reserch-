"""How the appointed land-use boards decided: every recorded Planning Board vote and every Zoning Board entry.

The Mayor appoints most of the Planning Board, and Mayors have said on the record that they appoint the Zoning Board
(``reference/appointments.csv``, ``reference/ties.csv``). This module makes those appointees' decisions countable:

* ``land_use_items`` / ``land_use_votes``: the Planning Board's recorded roll calls (2018 on) with each member's answer,
  read by ``boc_planning.vote_calls``. ``reference/planning_votes.csv`` says in a few words what each vote was on; a vote
  that is not in that file (a new meeting) is stored as 'not yet described', never guessed.
* ``land_use_appearances``: who appeared for an applicant or for the Township, in the minutes' own words
  (``reference/land_use_appearances.csv``); each quote is looked up on its page at every rebuild.
* ``zoning_entries``: each application in the Zoning Board's minutes with its outcome, tally, mover, seconder, recusals and
  the professionals named. Those minutes print a tally, not every member's answer. Homeowners' names and addresses are
  deliberately not stored: the page is, so anyone can read it there.

Usage:
    python boc_landuse.py            # rebuild the tables from stored page text (a few seconds, no network)
"""
from __future__ import annotations

import csv
import difflib
import logging
import re
import sqlite3
from pathlib import Path

from pydantic import BaseModel

import boc_planning as bp
from boc_business import on_page
from boc_db import connect
from boc_models import DocumentType

log = logging.getLogger(__name__)
REFERENCE = Path(__file__).resolve().parent / "reference"

SCHEMA = """
CREATE TABLE IF NOT EXISTS land_use_items (
    source_file TEXT NOT NULL, page_number INTEGER NOT NULL, vote_no INTEGER NOT NULL, meeting_date TEXT NOT NULL,
    matter_id TEXT, matter TEXT NOT NULL, kind TEXT, decision TEXT, tally TEXT NOT NULL, note TEXT,
    PRIMARY KEY (source_file, vote_no));
CREATE TABLE IF NOT EXISTS land_use_votes (
    source_file TEXT NOT NULL, page_number INTEGER NOT NULL, vote_no INTEGER NOT NULL, meeting_date TEXT NOT NULL,
    member TEXT NOT NULL, answer TEXT NOT NULL CHECK (answer IN ('YES','NO','ABSTAIN','RECUSED','EXCUSED','ABSENT','PRESENT')),
    PRIMARY KEY (source_file, vote_no, member));
CREATE TABLE IF NOT EXISTS land_use_appearances (
    matter_id TEXT NOT NULL, role TEXT NOT NULL, person TEXT, firm TEXT, source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL, quote TEXT NOT NULL, checked INTEGER);
CREATE TABLE IF NOT EXISTS zoning_entries (
    source_file TEXT NOT NULL, page_number INTEGER NOT NULL, entry_no INTEGER NOT NULL, meeting_date TEXT NOT NULL,
    outcome TEXT, yes INTEGER, no INTEGER, mover TEXT, seconder TEXT, recused TEXT, names TEXT,
    applicant TEXT, address TEXT, client TEXT,
    PRIMARY KEY (source_file, entry_no));
"""

# Zoning Board members named in its minutes since 2016 (appointed officials), and its attorney
ZB_MEMBERS = ("Frank Graziano", "Suzanne Brown", "Thomas Da Costa Lobo", "Gary Marino", "Mary Ryder", "Ralph Sirica",
              "Lou Fusaro", "Joseph Frusteri", "Peter Sirica", "Joseph Battaglia", "Daniel Tolve", "Gregory Tolve",
              "Patricia Doherty", "John Cafone", "Theresa Sullivan Duva", "Theresa Duva", "Yvette Wallace",
              "Lorraine Castro", "David Scheidel", "Daniel Fraginals", "Tammy Rossi", "Marc Calicchio", "Robin LePre",
              "Sean Demerjian", "Diana McGovern")
# lawyers, architects and planners who recur in those minutes
PROFESSIONALS = {
    "Thomas DiBiasi": r"di\s?bia[sz]", "Joseph Rinaldi / DiBiasi & Rinaldi": r"\brinaldi", "Robert Gaccione": r"gac+ione",
    "Meryl Gonchar": r"gonchar", "John Inglesino / Inglesino firm": r"ingles[il]?no", "Alan Mascera": r"mascera",
    "Dassa Haines / Joseph Haines": r"ha[il]nes\b|dassa", "Salvatore Corvino": r"corvino",
    "Mileto-Godsall": r"mi[l1]eto|godsa[l1]+", "Roselli": r"rosel+i", "Paul Bauman": r"\bbauman",
    "Paul Ricci (Township)": r"\bricci\b", "Pennoni (Township)": r"pen+oni"}
_PRO = {k: re.compile(v, re.I) for k, v in PROFESSIONALS.items()}

_ITEM = re.compile(r"(?m)^\W{0,4}N\s?[o0O]\s?[.·•:]?\s*(\d{1,2}|r|l|z|I)\s?[:.\s]\s*(.{4,110})$")
_N = r"(?<![\dA-Za-z])([\dOolIzr])\s*[-–—~]+\s*([\dOolIzr])(?![\dA-Za-z])"
_NB = _N.replace(r"(?<![\dA-Za-z])", r"(?<!\d)").replace("(?![", "[oO]?(?![")                    # in running text the scan drops spaces: 'avoteof7-0'
_HEAD = [
    ("denied", re.compile(r"(?i)\b(?:[dDI]\)?enied|denied)\b")),
    ("approved", re.compile(r"(?i)\ba[pn][pnr]?[ro]{1,3}[rvu][-\s]?e[-\s]?[dt]\b|\bapproved|\bgranted")),
    ("put off", re.compile(r"(?i)\badjour\w*|\bcarried|\bcontinued|\bpostponed|\btabled|\bremanded|not in attendance")),
    ("withdrawn", re.compile(r"(?i)\bwithdr[ae]wn?\b")), ("dismissed", re.compile(r"(?i)\bdismissed"))]
_DENY = re.compile(r"(?is)motion\s+to\s+deny[^.]{0,200}\..{0,80}?(?:approved|passed|carried|granted)[^.]{0,40}?" + _NB)
_DECIDED = re.compile(r"(?is)(?:vari\s*ance|application|motion|appeal|request|interpretation|extension|approval|certificate|"
                      r"resolution|site\s+plan|seconded)[^.]{0,120}?(granted|approved|passed|denied|rejected|defeated)"
                      r"[^.]{0,50}?" + _NB)
_PUT_OFF = re.compile(r"(?i)\badjourn|\bto\s+carry\s+this|carried\s+to\s+the|move\s+this\s+case\s+to|continued?\s+to\s+the")
_VOTED = re.compile(r"(?is)voted\s*in\s*favor\s*of\s*the\s*application\.\s*Board\s*members?\s+(.{3,80}?)\s*voted\s*no")
_MOVED = re.compile(r"(?is)(?:made|moved)\s+by\s+(.{4,40}?)\s*(?:,|and)?\s*(?:was\s+|is\s+)?seconded\s+by\s+(.{4,40}?)[.,;\n]")
_RECUSED = re.compile(r"([A-Z][\w.'’]+(?:\s+[A-Z][\w.'’]+){0,3})\s+(?:has\s+|is\s+|was\s+|also\s+)?recus(?:ed|es|ing)\b", re.S)


_APPLICANT = re.compile(r"(?is)(?:\bA|[\\,.{]{1,3})pp[l1I]icants?\s?[:;.]\s*(.{4,170}?)(?=\bB[l1I]ock|App[l1I]ication|Avplication|"
                        r"Appearances?|Letter\s?of|Your\s+request|\bwalls\b|\n\s*\n)")
# where the applicant's name ends and an address, a role or a law firm begins
_NAME_ENDS = re.compile(r"\s*(?:,?\s*\d|,\s*(?:Esq|Nut[l1]ey|[\dloOrzBt]{1,4}\s)|\|)")
_CLIENT = re.compile(r"(?is)(?:on\s*behalf\s*of\s*(?:your\s*(?:client|application),?\s*)?)\W{0,3}(.{4,70}?)\s*(?:,|\bat\s*the\b|\bfor\s*a\b|\|"
                     r"|\bApp[l1I]ication|\bto\s+[a-z])")


class Entry(BaseModel):
    page: int
    applicant: str | None = None
    address: str | None = None
    client: str | None = None
    outcome: str | None
    yes: int | None = None
    no: int | None = None
    mover: str | None = None
    seconder: str | None = None
    recused: list[str] = []
    names: list[str] = []


def _num(s: str) -> int:
    return int(s.translate(str.maketrans("OolIrz", "001117")))      # the scans print an old-style 7 as 'z' (seen on the pages)


def zoning_member(raw: str) -> str | None:
    """The board member a printed name stands for: 'Theresa Dura' is Theresa Duva; an unknown name is None."""
    k = re.sub(r"[^a-z ]", "", re.sub(r"\s+", " ", raw).lower()).strip()
    names = {m.lower(): m for m in ZB_MEMBERS}
    hit = difflib.get_close_matches(k, names, n=1, cutoff=0.74)
    if not hit:                                                     # 'P. Doherty', 'Mr. Cafone': one member of that surname
        last = k.split()[-1] if k.split() else ""
        same = {m for m in ZB_MEMBERS if len(last) > 3 and difflib.SequenceMatcher(None, last, m.split()[-1].lower()).ratio() >= 0.85}
        same = {"Theresa Sullivan Duva" if m == "Theresa Duva" else m for m in same}
        return same.pop() if len(same) == 1 else None
    m = names[hit[0]]
    return "Theresa Sullivan Duva" if m == "Theresa Duva" else m


def _tally(m: re.Match | None) -> tuple[int, int] | None:
    """A printed tally, if seven or fewer members could have cast it ('434-438' is a street address)."""
    if m is None:
        return None
    yes, no = _num(m.group(m.lastindex - 1)), _num(m.group(m.lastindex))
    return (yes, no) if 3 <= yes + no <= 7 else None


def _outcome(head: str, body: str) -> tuple[str | None, int | None, int | None]:
    none = (None, None)
    results = [(m, _tally(m)) for m in _DECIDED.finditer(body)
               if not re.search(r"(?i)adjourn|carry|carried\s+to|withdraw", m.group(0))]
    refused = _DENY.search(body)
    for word, rx in _HEAD:
        if (hit := rx.search(head)) is not None:
            votes = _tally(re.search(_N, head[hit.end():]))
            if votes is None and word in ("approved", "denied"):
                votes = next((t for _, t in reversed(results) if t), None)
            return word, *((votes or none) if word in ("approved", "denied") else none)
    granted = [t for m, t in results if t and m.group(1).lower() in ("granted", "approved", "passed")
               and not re.search(r"(?is)motion\s+to\s*deny", body[max(0, m.start() - 160): m.end()])]
    if refused is not None:                                         # one request in the case can be granted and another refused
        return ("approved in part", *granted[0]) if granted else ("denied", *(_tally(refused) or none))
    if (m := _VOTED.search(body)) is not None:
        against = len(re.findall(r",|\band\b", m.group(1))) + 1
        return "approved", None, against
    found = [(m, t) for m, t in results if t]
    if found:
        m, t = found[-1]
        return ("denied" if m.group(1).lower() in ("denied", "rejected", "defeated") else "approved"), *t
    if re.search(r"(?i)members?\s*voting\s*in\s*favor\s*of\s*the\s*(?:variance|application)\s*were", body):
        return "approved", None, None                               # the members are named, no tally is printed
    if _PUT_OFF.search(body):
        return "put off", None, None
    if re.search(r"(?i)withdr[ae]w", body):
        return "withdrawn", None, None
    return None, None, None


def _spaced(s: str) -> str:
    """'Mr.and Mrs.MichaelWeseloh' as 'Mr. and Mrs. Michael Weseloh': the scans drop spaces, never inside Mc/Mac/De names."""
    s = re.sub(r"\s+", " ", s).strip(" ,.|;")
    s = re.sub(r"\b(Mrs?|Ms|Dr)\.?(?=[A-Z&a])", r"\1. ", s)
    return re.sub(r"\s+", " ", re.sub(r"(?<!\bMc)(?<!\bMac)(?<!\bDe)(?<!\bDi)(?<!\bDa)(?<!\bLa)(?<!\bLo)(?<!\bLe)(?<=[a-z])(?=[A-Z][a-z])",
                                       " ", s)).strip()


def _who_applied(head: str, body: str) -> tuple[str | None, str | None, str | None]:
    """The applicant, the property and the client a lawyer applied for, as printed."""
    m = _APPLICANT.search(body[:900])
    applicant = client = None
    if m:
        end = _NAME_ENDS.search(m.group(1))
        applicant = _spaced(m.group(1)[: end.start()] if end else m.group(1)) or None
        if applicant and end and re.match(r"\s*,?\s*Esq", m.group(1)[end.start():]):
            applicant += ", Esq."                                   # the lawyer is printed as the applicant
        elif applicant:
            applicant = re.sub(r"\s+Esq\.?$", ", Esq.", applicant)
    if (c := _CLIENT.search(re.split(r"(?i)appearances?\s?:", body[:1200])[0])) is not None and re.match(r"[A-Z\d]", c.group(1)):
        client = _spaced(re.sub(r"\(.*", "", c.group(1)))
        if applicant and re.sub(r"\W|Mrs?|Ms", "", client).lower() in re.sub(r"\W|Mrs?|Ms", "", applicant).lower():
            client = None                                           # people applying for themselves
    glued = re.search(r"(?i)approved|denied|carried|adjourned|continued|withdrawn|dismissed", head)
    cut = min([h.start() for _, rx in _HEAD if (h := rx.search(head))] + [glued.start() if glued else len(head)])
    return applicant, _spaced(re.sub(r"[\s~–—-]+(?:CARRIED)?$", "", head[:cut])) or None, client


def read_zoning(pages: list[tuple[int, str]]) -> list[Entry]:
    """The applications in one set of Zoning Board minutes ('No. 2  <address>  APPROVED 5-1', 'Applicant: …')."""
    text, marks = "", []
    for p, t in pages:
        marks.append((len(text), p))
        text += (t or "") + "\n"
    heads = [m for m in _ITEM.finditer(text) if re.search(r"(?i)applicant|application", text[m.end():m.end() + 260])]
    out: list[Entry] = []
    for i, m in enumerate(heads):
        body = text[m.start(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        outcome, yes, no = _outcome(m.group(2), body)
        moved = list(_MOVED.finditer(body))
        recused = {z for r in _RECUSED.finditer(body) if (z := zoning_member(r.group(1)))}
        applicant, address, client = _who_applied(m.group(2), body)
        out.append(Entry(applicant=applicant, address=address, client=client, page=[p for o, p in marks if o <= m.start()][-1], outcome=outcome, yes=yes, no=no,
                         mover=zoning_member(moved[-1].group(1)) if moved else None,
                         seconder=zoning_member(moved[-1].group(2)) if moved else None, recused=sorted(recused),
                         names=[k for k, rx in _PRO.items() if rx.search(body)]))
    return out


def _csv(name: str, folder: Path) -> list[dict[str, str]]:
    path = folder / name
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _copies(conn: sqlite3.Connection) -> set[str]:
    has = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'document_copies'").fetchone()
    return {r[0] for r in conn.execute("SELECT source_file FROM document_copies")} if has else set()


def rebuild(conn: sqlite3.Connection, folder: Path = REFERENCE) -> dict[str, int]:
    """Rebuild the four tables. Returns counts, with the reference rows that no longer match a page."""
    for t in ("land_use_items", "land_use_votes", "land_use_appearances", "zoning_entries"):
        conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.executescript(SCHEMA)
    skip = _copies(conn)
    known = {(r["source_file"], int(r["nth"])): r for r in _csv("planning_votes.csv", folder)}
    n = {"planning_votes": 0, "not_described": 0, "appearances": 0, "quotes_not_found": 0, "zoning_entries": 0}

    def pages_of(src: str) -> list[tuple[int, str]]:
        return conn.execute("SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number", (src,)).fetchall()

    for src, day in conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = ? AND meeting_date "
                                 "IS NOT NULL AND title LIKE 'Planning Board minutes:%' ORDER BY meeting_date",
                                 (DocumentType.PLANNING_BOARD.value,)).fetchall():
        if src in skip:
            continue
        pages = [(r[0], r[1]) for r in pages_of(src)]
        for i, call in enumerate(bp.vote_calls(bp._numbered_lines(pages)), 1):
            k = known.get((src, i))
            page = call.entries[0][2]
            if k is not None and (int(k["page"]) != page or k["tally"] != call.tally):
                log.warning("%s vote %d reads %s on p.%d; the reference file says %s on p.%s", src, i, call.tally, page,
                            k["tally"], k["page"])
                k = None
            n["planning_votes"] += 1
            n["not_described"] += k is None
            conn.execute("INSERT INTO land_use_items VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (src, page, i, day, k["matter_id"] if k else None, k["matter"] if k else "not yet described",
                          k["kind"] if k else None, k["decision"] if k else None, call.tally, (k["note"] or None) if k else None))
            conn.executemany("INSERT INTO land_use_votes VALUES (?,?,?,?,?,?)",
                             [(src, pg, i, day, who, answer) for who, answer, pg in call.entries])
    for r in _csv("land_use_appearances.csv", folder):
        ok = on_page(conn, r["source_file"], int(r["page"]), r["quote"])
        n["appearances"] += 1
        n["quotes_not_found"] += ok is False
        conn.execute("INSERT INTO land_use_appearances VALUES (?,?,?,?,?,?,?,?)",
                     (r["matter_id"], r["role"], r["person"] or None, r["firm"] or None, r["source_file"], int(r["page"]),
                      r["quote"], None if ok is None else int(ok)))
    for src, day in conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'other_board' AND "
                                 "meeting_date IS NOT NULL AND source_file LIKE '%Zoning%minutes%' ORDER BY meeting_date").fetchall():
        if src in skip:
            continue
        for i, e in enumerate(read_zoning([(r[0], r[1]) for r in pages_of(src)]), 1):
            n["zoning_entries"] += 1
            conn.execute("INSERT INTO zoning_entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (src, e.page, i, day, e.outcome, e.yes, e.no, e.mover, e.seconder, "; ".join(e.recused) or None,
                          "; ".join(e.names) or None, e.applicant, e.address, e.client))
    conn.commit()
    return n


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    print(rebuild(connect()))
