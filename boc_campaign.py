"""Outside record: campaign-finance filing summaries (NJ ELEC) for Board members.

ELEC's own website refuses automated access, so this data enters the knowledge base only from a document the
user supplies: a Word (.docx) compilation of ELEC's online summary tables, one section per commissioner and one
sub-section per election, e.g.

    5. Commissioner Mauro G. Tucci (ELEC Name: TUCCI, MAURO G)          <- Heading 2
    2024 Municipal - May (Nutley Town | Municipal Office | Nonpartisan) <- Heading 3
    ELEC Summary (eid=414626) | Total Contributions: $47,870.00 | Total Expenses: $129,236.91
    | Date Received | Report Type | Period | Amendment # |             <- the filings, one table row each

Such a document is NOT a Township record and nothing here checks it against ELEC. It is stored as
``document_type = 'outside_record'``: its text goes to ``pages`` (one "page" per Heading-2 section, so a quote can
be verified), its election summaries to ``campaign_finance`` and its filing logs to ``campaign_filings``, every
row with its file, section and verbatim line. The agent says where such figures come from whenever it uses them.

    python boc_campaign.py --import "Nutley Board of Commissioners - NJ ELEC Campaign Finance History.docx"
    python boc_campaign.py --contributions "All_Nutley_BoC_ELEC_Contributions.xlsx"   # itemized, from ELEC's search
    python boc_campaign.py --rematch          # after new bill lists: recompute donor / payee name matches
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re
import shutil
import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from pydantic import BaseModel

from boc_config import get_settings
from boc_models import Chunk, DocumentType

log = logging.getLogger("boc_campaign")

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

CAMPAIGN_SCHEMA = """
CREATE TABLE IF NOT EXISTS campaign_finance (
    member_key          TEXT NOT NULL,     -- KELLY, EVANS, ... (same keys as member_terms)
    person              TEXT NOT NULL,
    elec_name           TEXT,              -- the name ELEC files under: 'TUCCI, MAURO G'
    election_year       INTEGER NOT NULL,
    election            TEXT NOT NULL,     -- '2024 Municipal - May', '2014 General'
    jurisdiction        TEXT,              -- 'Nutley Town', 'Essex County'
    office              TEXT,
    party               TEXT,
    elec_eid            TEXT,              -- ELEC's id for the candidate's filings for that election
    total_contributions REAL,              -- as ELEC's online summary shows them
    total_expenses      REAL,
    filings             INTEGER,           -- reports logged for that election
    first_filing        TEXT,              -- ISO date of the earliest / latest report received
    last_filing         TEXT,
    source_file         TEXT NOT NULL,
    page_number         INTEGER NOT NULL,  -- the document's section
    quote               TEXT NOT NULL,     -- the summary line, verbatim
    PRIMARY KEY (source_file, member_key, election)
);
CREATE TABLE IF NOT EXISTS campaign_filings (
    member_key    TEXT NOT NULL,
    election      TEXT NOT NULL,
    elec_eid      TEXT,
    row_no        INTEGER NOT NULL,
    date_received TEXT,                    -- ISO date
    report_type   TEXT,                    -- D-1, R-1, C-1, RQ, R1-Q, 72/24 HR ...
    period        TEXT,
    amendment     TEXT,
    source_file   TEXT NOT NULL,
    page_number   INTEGER NOT NULL,
    PRIMARY KEY (source_file, member_key, election, row_no)
);
-- ELEC's itemized contributions (its campaign-finance search exported to .xlsx): one row per contribution.
-- In ``pages`` each spreadsheet row is one "page" (page_number = row_number), as the sheet displays it.
CREATE TABLE IF NOT EXISTS campaign_contributions (
    source_file       TEXT NOT NULL,
    row_number        INTEGER NOT NULL,    -- the spreadsheet row (row 1 is the header)
    member_key        TEXT,                -- recipient as a Board member key (KELLY, EVANS, ...)
    recipient         TEXT,                -- ELEC's candidate name: 'TUCCI, MAURO G'
    elec_eid          TEXT,
    election_year     INTEGER,
    location          TEXT,                -- 'NUTLEY TOWN', 'ESSEX COUNTY'
    is_individual     INTEGER,
    contributor       TEXT,                -- a person 'FIRST MI LAST SUFFIX' or an organisation's name
    contributor_key   TEXT,                -- payee_family() of the contributor
    employer          TEXT,
    employer_key      TEXT,
    occupation        TEXT,
    contributor_type  TEXT,                -- INDIVIDUAL, BUSINESS/CORP, UNION PAC, MISC/ OTHER (unitemized) ...
    contribution_type TEXT,                -- MONETARY, IN-KIND ...
    contribution_date TEXT,                -- ISO date
    amount            REAL,
    PRIMARY KEY (source_file, row_number)
);
CREATE INDEX IF NOT EXISTS ix_contrib_member ON campaign_contributions(member_key, election_year);
CREATE INDEX IF NOT EXISTS ix_contrib_key ON campaign_contributions(contributor_key);
CREATE INDEX IF NOT EXISTS ix_contrib_employer ON campaign_contributions(employer_key);
-- Contributors (or the employers they listed) whose name matches a payee on the Township's bill lists.
-- match_basis ends in ' (similar name)' when one name begins with the other ('DASSA HAINES' / 'DASSA HAINES ARCHITECTS').
CREATE TABLE IF NOT EXISTS campaign_vendor_matches (
    match_basis       TEXT NOT NULL,       -- 'contributor' (the giver is the payee) or 'employer' (giver's employer)
    name_key          TEXT NOT NULL,       -- the shared payee_family() key
    contributor_names TEXT,                -- as ELEC lists them (contributor or employer)
    member_key        TEXT NOT NULL,
    contributions     INTEGER,
    contributed       REAL,
    first_contribution TEXT,
    last_contribution TEXT,
    contribution_rows TEXT,                -- spreadsheet rows, for citation
    individual        INTEGER,             -- 1 when the givers are people (a shared name is weak evidence)
    payee_names       TEXT,                -- as the bill lists print them
    payments          INTEGER,
    paid              REAL,
    first_payment     TEXT,
    last_payment      TEXT,
    resolutions       TEXT,                -- agenda resolutions whose description names the payee: 'RES 284-26 (2026-10-20)'
    source_file       TEXT NOT NULL,       -- the contributions spreadsheet
    PRIMARY KEY (source_file, match_basis, name_key, member_key)
);
"""

_FILLER = {"OF", "THE", "AND", "ACCT", "ACCOUNT", "CO", "COMPANY", "INC", "LLC", "LLP", "PLLC", "CORP", "CORPORATION",
           "NJ", "NEW", "JERSEY", "LTD", "LP", "PC", "PA", "ESQ", "ESQS", "INCORPORATED", "ASSOCIATES", "ASSOC", "GROUP"}
# Names too general to link a giver to a payee ('TOWNSHIP OF NUTLEY' is the employer of Township staff).
_GENERIC_KEYS = {"NUTLEYTWP", "NUTLEYTOWNSHIP", "TOWNSHIPNUTLEY", "NUTLEY", "SELF", "SELFEMPLOYED", "RETIRED", "NONE",
                 "HOMEMAKER", "NOTEMPLOYED", "UNEMPLOYED", "STATE", "COUNTYESSEX", "ESSEXCOUNTY", "STUDENT", "NA",
                 "BELLEVILLE", "NEWARK", "CLIFTON", "BLOOMFIELD", "NUTLEYBOARDEDUCATION", "NUTLEYPUBLICSCHOOLS"}


# Public employers (another town, a police department) are not vendors in the pay-to-play sense.
_PUBLIC_EMPLOYER = re.compile(r"TOWNSHIP|BOROUGH|COUNTY|POLICE|BOARDEDUCATION|PUBLICSCHOOLS|STATENJ|^CITY")
_BUSINESS_MARK = re.compile(r"\b(?:INC|LLC|LLP|PLLC|CO|CORP|COMPANY|CORPORATION|PC|PA|LTD|GROUP|ASSOCIATES|AGENCY|"
                            r"SERVICES?|ENTERPRISES|INDUSTRIES|PUBLISHING|STRATEGIES|CONSTRUCTION|CONTRACTORS)\b|&")


def looks_like_person(name: str, first_names: set[str]) -> bool:
    """'FRANK GABRIELE', 'JOHN GIZZO ESQ': two or three words, the first a given name ELEC lists for some giver, and
    no business word. Such an 'employer' is a person, and the report does not name private individuals."""
    toks = re.findall(r"[A-Z]+", _plain(name))
    if re.search(r"\bESQS?\b|\bDDS\b|\bCPA\b|\bMD\b", " ".join(toks)):
        return True
    toks = [t for t in toks if len(t) > 1]
    return 2 <= len(toks) <= 3 and toks[0] in first_names and not _BUSINESS_MARK.search(_plain(name))


def payee_family(name: str) -> str:
    """One key for one payee printed several ways: 'BEDERSON & CO' and 'BEDERSON & COMPANY LLP' -> 'BEDERSON'."""
    plain = re.sub(r"['\u2019`]", "", (name or "").upper())  # O'TOOLE and OTOOLE are one name
    toks = [t for t in re.findall(r"[A-Z0-9]+", plain) if len(t) > 1 and t not in _FILLER]
    return "".join(toks)


class Block(BaseModel):
    kind: str                       # 'p' or 'table'
    style: str = ""
    text: str = ""
    rows: list[list[str]] = []
    page_number: int = 1


class Filing(BaseModel):
    date_received: str | None
    report_type: str
    period: str
    amendment: str


class ElectionSummary(BaseModel):
    member_key: str
    person: str
    elec_name: str
    election_year: int
    election: str
    jurisdiction: str
    office: str
    party: str
    elec_eid: str | None
    total_contributions: float | None
    total_expenses: float | None
    filings: list[Filing] = []
    page_number: int
    quote: str


class CampaignDocument(BaseModel):
    title: str
    blocks: list[Block]
    elections: list[ElectionSummary]
    stated_totals: dict[str, tuple[float | None, float | None]] = {}   # member_key -> master-table totals

    def total_mismatches(self) -> list[str]:
        """Members whose summary-table totals differ from the sum of their elections."""
        out = []
        for key, (c, e) in self.stated_totals.items():
            mine = [x for x in self.elections if x.member_key == key]
            sc = round(sum(x.total_contributions or 0 for x in mine), 2)
            se = round(sum(x.total_expenses or 0 for x in mine), 2)
            if (c is not None and abs(sc - c) > 0.005) or (e is not None and abs(se - e) > 0.005):
                out.append(f"{key}: summary table {c}/{e}, elections add up to {sc}/{se}")
        return out


def _ptext(p: ET.Element) -> str:
    return "".join(t.text or "" for t in p.iter(_W + "t")).strip()


def read_docx_blocks(path: Path) -> list[Block]:
    """Paragraphs and tables in document order; a new 'page' starts at each Heading 2 after the first."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(_W + "body")
    blocks: list[Block] = []
    page, seen_h2 = 1, False
    for el in body if body is not None else []:
        if el.tag == _W + "p":
            st = el.find(f"{_W}pPr/{_W}pStyle")
            style = st.get(_W + "val", "") if st is not None else ""
            text = _ptext(el)
            if not text:
                continue
            if style == "Heading2":
                page += 1 if seen_h2 else 0
                seen_h2 = True
            blocks.append(Block(kind="p", style=style, text=text, page_number=page))
        elif el.tag == _W + "tbl":
            rows = [[" ".join(_ptext(p) for p in tc.iter(_W + "p")).strip() for tc in tr.iter(_W + "tc")]
                    for tr in el.iter(_W + "tr")]
            blocks.append(Block(kind="table", rows=rows, page_number=page))
    return blocks


def page_texts(blocks: list[Block]) -> dict[int, str]:
    """The text of each section, as it is stored in ``pages`` (table rows joined with ' | ')."""
    out: dict[int, list[str]] = {}
    for b in blocks:
        lines = [b.text] if b.kind == "p" else [" | ".join(r) for r in b.rows]
        out.setdefault(b.page_number, []).extend(lines)
    return {p: "\n".join(v) for p, v in out.items()}


_MEMBER = re.compile(r"^\d+\.\s+(?:Mayor|Deputy Mayor|Commissioner)\s+(?:Dr\.\s+)?(.+?)\s*\(ELEC Name:\s*([^)]+)\)", re.I)
_ELECTION = re.compile(r"^(\d{4})\s+(.+?)\s*\(\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^)]+?)\s*\)$")
_SUMMARY = re.compile(r"ELEC Summary\s*\(eid=(\d+)\).*?Total Contributions:\s*\$\s*([\d,]+(?:\.\d{2})?)"
                      r".*?Total Expenses:\s*\$\s*([\d,]+(?:\.\d{2})?)", re.I)
_MONEY = re.compile(r"\$\s*([\d,]+(?:\.\d{2})?)")


def _amount(s: str) -> float:
    return float(s.replace(",", ""))


def _iso(d: str) -> str | None:
    try:
        return dt.datetime.strptime(d.strip(), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return None


def _member_key(elec_name: str) -> str:
    return re.sub(r"[^A-Z]", "", elec_name.split(",")[0].upper())


def parse_campaign_document(path: Path) -> CampaignDocument:
    blocks = read_docx_blocks(path)
    title = next((b.text for b in blocks if b.style == "Title"), blocks[0].text if blocks else path.name)
    elections: list[ElectionSummary] = []
    stated: dict[str, tuple[float | None, float | None]] = {}
    member: tuple[str, str, str] | None = None        # key, person, elec name
    current: ElectionSummary | None = None
    for b in blocks:
        if b.kind == "p" and b.style == "Heading2":
            m = _MEMBER.match(b.text)
            member = (_member_key(m.group(2)), m.group(1).strip(), m.group(2).strip()) if m else None
            current = None
            continue
        if b.kind == "p" and b.style == "Heading3":
            m = _ELECTION.match(b.text)
            current = None
            if member and m:
                current = ElectionSummary(
                    member_key=member[0], person=member[1], elec_name=member[2], election_year=int(m.group(1)),
                    election=f"{m.group(1)} {m.group(2).strip()}", jurisdiction=m.group(3), office=m.group(4),
                    party=m.group(5), elec_eid=None, total_contributions=None, total_expenses=None,
                    page_number=b.page_number, quote=b.text)
                elections.append(current)
            continue
        if b.kind == "p" and current is not None and current.elec_eid is None:
            m = _SUMMARY.search(b.text)
            if m:
                current.elec_eid, current.quote = m.group(1), b.text
                current.total_contributions, current.total_expenses = _amount(m.group(2)), _amount(m.group(3))
            continue
        if b.kind == "table" and b.rows:
            head = [h.lower() for h in b.rows[0]]
            if current is not None and head[:2] == ["date received", "report type"]:
                for r in b.rows[1:]:
                    r = (r + ["", "", "", ""])[:4]
                    current.filings.append(Filing(date_received=_iso(r[0]), report_type=r[1], period=r[2],
                                                  amendment=r[3]))
            elif head and head[0] == "commissioner" and "total reported contributions" in head:
                ci, ei = head.index("total reported contributions"), head.index("total reported expenses")
                for r in b.rows[1:]:
                    surname = re.sub(r"[^A-Z ]", "", r[0].upper()).split()
                    if surname:
                        c, e = _MONEY.search(r[ci]), _MONEY.search(r[ei])
                        stated[surname[-1] if surname[-1] not in ("III", "JR", "SR", "II") else surname[-2]] = (
                            _amount(c.group(1)) if c else None, _amount(e.group(1)) if e else None)
    return CampaignDocument(title=title, blocks=blocks, elections=elections, stated_totals=stated)


def _lines(b: Block) -> list[str]:
    return [b.text] if b.kind == "p" else [" | ".join(r) for r in b.rows]


def _chunks(source_file: str, doc: CampaignDocument) -> list[Chunk]:
    """One chunk per election (its heading, summary line and filing log), one per other section. A chunk's text
    is the section's own wording, line for line as in ``pages`` and marked with its "page" ([[p.N]]), so any span
    of it can be quoted and verified; who and which election go in ``section`` (searched, never quoted)."""
    out: list[Chunk] = []
    groups: list[tuple[int, str, list[str]]] = []      # (page, section label, lines)
    member = ""
    for b in doc.blocks:
        if b.kind == "p" and b.style == "Heading2":
            m = _MEMBER.match(b.text)
            member = m.group(1).strip() if m else ""
            groups.append((b.page_number, b.text[:120], _lines(b)))
        elif b.kind == "p" and b.style == "Heading3" and member and _ELECTION.match(b.text):
            groups.append((b.page_number, f"{member} {b.text}"[:160], _lines(b)))
        elif groups and groups[-1][0] == b.page_number:
            groups[-1][2].extend(_lines(b))
        else:
            groups.append((b.page_number, (b.text or "")[:120], _lines(b)))
    for i, (page, label, lines) in enumerate(groups):
        out.append(Chunk(chunk_id=f"{source_file}#p{page}#g{i}", text=f"[[p.{page}]]\n" + "\n".join(lines),
                         source_file=source_file, page_number=page, page_end=page,
                         document_type=DocumentType.OUTSIDE.value, section=label))
    return out


def store_campaign_document(conn: sqlite3.Connection, path: Path, force: bool = False) -> dict[str, int]:
    """Register the document once (by SHA-256), keep a copy under data/outside/, and fill the tables."""
    from boc_rag import index_chunks  # imported here: boc_rag imports the vector store lazily

    conn.executescript(CAMPAIGN_SCHEMA)
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if not force and conn.execute("SELECT 1 FROM processed_files WHERE sha256 = ?", (sha,)).fetchone():
        return {"skipped_duplicate": 1}
    name = "outside_" + re.sub(r"[^A-Za-z0-9._-]+", "_", re.sub(r"^[0-9a-f]{8}-", "", path.name))
    dest = get_settings().data_dir / "outside" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != path.resolve():
        shutil.copyfile(path, dest)
    doc = parse_campaign_document(dest)
    texts = page_texts(doc.blocks)
    with conn:
        conn.execute("DELETE FROM pages WHERE source_file = ?", (name,))
        conn.execute("DELETE FROM campaign_finance WHERE source_file = ?", (name,))
        conn.execute("DELETE FROM campaign_filings WHERE source_file = ?", (name,))
        conn.execute("DELETE FROM processed_files WHERE source_file = ?", (name,))
        conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, "
                     "page_count, ocr_pages) VALUES (?,?,?,?,?,?,?,0)",
                     (sha, name, None, None, DocumentType.OUTSIDE.value, doc.title, len(texts)))
        conn.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)",
                         [(name, p, t) for p, t in texts.items()])
        for e in doc.elections:
            dates = sorted(f.date_received for f in e.filings if f.date_received)
            conn.execute("INSERT INTO campaign_finance VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (e.member_key, e.person, e.elec_name, e.election_year, e.election, e.jurisdiction, e.office,
                          e.party, e.elec_eid, e.total_contributions, e.total_expenses, len(e.filings),
                          dates[0] if dates else None, dates[-1] if dates else None, name, e.page_number, e.quote))
            conn.executemany("INSERT INTO campaign_filings VALUES (?,?,?,?,?,?,?,?,?,?)",
                             [(e.member_key, e.election, e.elec_eid, i, f.date_received, f.report_type, f.period,
                               f.amendment, name, e.page_number) for i, f in enumerate(e.filings, start=1)])
        index_chunks(conn, name, _chunks(name, doc))
    mism = doc.total_mismatches()
    for m in mism:
        log.warning("totals do not add up: %s", m)
    return {"elections": len(doc.elections), "filings": sum(len(e.filings) for e in doc.elections),
            "sections": len(texts), "total_mismatches": len(mism)}


_SS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def read_xlsx_rows(path: Path) -> list[tuple[int, list[str]]]:
    """The first worksheet as (row number, cell strings), without third-party libraries."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = ["".join(t.text or "" for t in si.iter(_SS + "t"))
                      for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(_SS + "si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out: list[tuple[int, list[str]]] = []
    for r in sheet.iter(_SS + "row"):
        cells: dict[int, str] = {}
        for c in r.iter(_SS + "c"):
            col = 0
            for ch in re.match(r"[A-Z]+", c.get("r", "A")).group(0):
                col = col * 26 + ord(ch) - 64
            t, v = c.get("t"), c.find(_SS + "v")
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(_SS + "t"))
            else:
                val = v.text if v is not None and v.text else ""
            cells[col - 1] = val
        if cells:
            out.append((int(r.get("r")), [cells.get(i, "") for i in range(max(cells) + 1)]))
    return out


def _num(v: str) -> str:
    """'2024.0' -> '2024', '1850.0' -> '1850', '12.5' -> '12.5' (as the sheet displays whole numbers)."""
    try:
        f = float(v)
    except ValueError:
        return v
    return str(int(f)) if f == int(f) else str(f)


def _excel_date(v: str) -> str | None:
    try:
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))).isoformat()
    except ValueError:
        return _iso(v)


_CONTRIB_COLUMNS = ("IsIndividual", "FirstName", "MI", "LastName", "Suffix", "NonIndName", "EmpName", "OccupationName",
                    "ContributorType", "ContributionType", "ContributionDate", "ContributionAmount", "EntityName",
                    "Location", "ElectionYear", "EID")


def store_contributions(conn: sqlite3.Connection, path: Path, force: bool = False) -> dict[str, int]:
    """Import ELEC's itemized contributions export (.xlsx, columns as ELEC names them) once, by SHA-256."""
    conn.executescript(CAMPAIGN_SCHEMA)
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if not force and conn.execute("SELECT 1 FROM processed_files WHERE sha256 = ?", (sha,)).fetchone():
        return {"skipped_duplicate": 1}
    rows = read_xlsx_rows(path)
    if not rows or [h.strip() for h in rows[0][1][:len(_CONTRIB_COLUMNS)]] != list(_CONTRIB_COLUMNS):
        raise ValueError(f"{path.name}: not an ELEC contributions export (expected columns {_CONTRIB_COLUMNS})")
    name = "outside_" + re.sub(r"[^A-Za-z0-9._-]+", "_", re.sub(r"^[0-9a-f]{8}-", "", path.name))
    dest = get_settings().data_dir / "outside" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != path.resolve():
        shutil.copyfile(path, dest)
    keys = {re.sub(r"[^A-Z]", "", e.split(",")[0].upper()): e for (e,) in conn.execute(
        "SELECT DISTINCT member_key FROM member_terms")}
    recs, pages = [], [(name, 1, " | ".join(rows[0][1]))]
    for rn, cells in rows[1:]:
        d = dict(zip(_CONTRIB_COLUMNS, (cells + [""] * 16)[:16]))
        date = _excel_date(d["ContributionDate"]) if d["ContributionDate"] else None
        shown = [(date or d[k]) if k == "ContributionDate" else _num(d[k]) if k in ("ContributionAmount", "ElectionYear", "EID")
                 else d[k] for k in _CONTRIB_COLUMNS]
        pages.append((name, rn, " | ".join(shown)))
        person = " ".join(x for x in (d["FirstName"], d["MI"], d["LastName"], d["Suffix"]) if x.strip())
        who = d["NonIndName"].strip() or person
        member = re.sub(r"[^A-Z]", "", d["EntityName"].split(",")[0].upper())
        recs.append((name, rn, member if member in keys else None, re.sub(r"\s+", " ", d["EntityName"]).strip(),
                     _num(d["EID"]), int(float(d["ElectionYear"])) if d["ElectionYear"] else None, d["Location"],
                     1 if d["IsIndividual"].upper() == "Y" else 0, who, payee_family(who), d["EmpName"].strip(),
                     payee_family(d["EmpName"]), d["OccupationName"].strip(), d["ContributorType"].strip(),
                     d["ContributionType"].strip(), date, float(d["ContributionAmount"] or 0)))
    with conn:
        for t in ("pages", "campaign_contributions", "campaign_vendor_matches", "processed_files"):
            conn.execute(f"DELETE FROM {t} WHERE source_file = ?", (name,))
        conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, "
                     "page_count, ocr_pages) VALUES (?,?,?,?,?,?,?,0)",
                     (sha, name, None, None, DocumentType.OUTSIDE.value,
                      "NJ ELEC itemized contributions to Board members (user-supplied export)", len(pages)))
        conn.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?,?,?,0)", pages)
        conn.executemany("INSERT INTO campaign_contributions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", recs)
        n = match_vendors(conn, name)
    return {"contributions": len(recs), "rows_without_member": sum(1 for r in recs if r[2] is None),
            "vendor_matches": n}


def match_vendors(conn: sqlite3.Connection, source_file: str) -> int:
    """Fill campaign_vendor_matches: givers (or their listed employers) whose payee_family() equals a bill-list
    payee's. Keys shorter than 6 letters, and general ones (the Township itself, 'SELF', 'RETIRED'), are skipped."""
    payees: dict[str, list] = {}
    for vendor, n, total, first, last in conn.execute(
            "SELECT vendor, COUNT(*), SUM(amount), MIN(meeting_date), MAX(meeting_date) FROM payments GROUP BY vendor"):
        k = payee_family(vendor)
        if len(k) < 6 or k in _GENERIC_KEYS:
            continue
        g = payees.setdefault(k, [set(), 0, 0.0, first, last])
        g[0].add(vendor); g[1] += n; g[2] += total or 0.0; g[3] = min(g[3], first); g[4] = max(g[4], last)
    conn.execute("DELETE FROM campaign_vendor_matches WHERE source_file = ?", (source_file,))
    first_names = {f for (f,) in conn.execute(
        "SELECT DISTINCT UPPER(substr(contributor, 1, instr(contributor || ' ', ' ') - 1)) FROM campaign_contributions "
        "WHERE is_individual = 1 AND source_file = ?", (source_file,))} - {""}
    out = 0
    for basis, keycol, namecol in (("contributor", "contributor_key", "contributor"), ("employer", "employer_key", "employer")):
        groups = conn.execute(
            f"SELECT {keycol}, member_key, GROUP_CONCAT(DISTINCT {namecol}), COUNT(*), SUM(amount), "
            "MIN(contribution_date), MAX(contribution_date), GROUP_CONCAT(row_number), "
            f"MAX(is_individual) * (CASE WHEN '{basis}' = 'contributor' THEN 1 ELSE 0 END) "
            "FROM campaign_contributions "
            f"WHERE source_file = ? AND member_key IS NOT NULL AND {keycol} <> '' GROUP BY {keycol}, member_key",
            (source_file,)).fetchall()
        for key, member, names, n, amt, first, last, rows_, individual in groups:
            if key in _GENERIC_KEYS or _PUBLIC_EMPLOYER.search(key):
                continue
            found = [(basis, payees[key])] if key in payees else []
            near = [g for k, g in payees.items() if k != key and min(len(k), len(key)) >= 9
                    and (k.startswith(key) or key.startswith(k))]
            if near and not individual:
                found.append((basis + " (similar name)", [set().union(*(g[0] for g in near)), sum(g[1] for g in near),
                              sum(g[2] for g in near), min(g[3] for g in near), max(g[4] for g in near)]))
            if basis == "employer" and looks_like_person(names.split(",")[0], first_names):
                individual = 1
            for how, p in found:
                conn.execute("INSERT INTO campaign_vendor_matches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             (how, key, names, member, n, round(amt, 2), first, last, rows_, individual,
                              "; ".join(sorted(p[0])), p[1], round(p[2], 2), p[3], p[4],
                              "; ".join(resolutions_naming(conn, sorted(p[0]))), source_file))
                out += 1
    return out


_NAME_WORDS_SKIP = _FILLER | {"NUTLEY", "TOWNSHIP", "COUNTY", "ESSEX", "SERVICES", "SERVICE", "SUPPLY", "SALES",
                               "ESQS", "INC", "LLC"}


def _plain(text: str) -> str:
    """Upper case without apostrophes or hyphens: "O'TOOLE" = 'OTOOLE', 'TURN-OUT' = 'TURNOUT', 'SHOP-RITE' = 'SHOPRITE'."""
    return re.sub(r"['\u2019`-]", "", (text or "").upper())


def resolutions_naming(conn: sqlite3.Connection, payee_names: list[str]) -> list[str]:
    """Agenda resolutions whose description has every distinctive word of one of the payee's printed names, as
    whole words ('LSG CONTRACTORS' needs both LSG and CONTRACTORS). A name left with one short word names nothing."""
    found: dict[str, str] = {}
    for name in payee_names:
        words = [w for w in re.findall(r"[A-Z0-9]{3,}", _plain(name)) if w not in _NAME_WORDS_SKIP]
        if not words or (len(words) == 1 and len(words[0]) < 6):
            continue
        pats = [re.compile(rf"\b{re.escape(w)}\b") for w in words]
        for mid, md, desc in conn.execute(
                "SELECT measure_id, meeting_date, description FROM agenda_items WHERE item_type = 'resolution' "
                "AND UPPER(REPLACE(REPLACE(description, '-', ''), '''', '')) LIKE ?", (f"%{max(words, key=len)}%",)):
            if all(p.search(_plain(desc)) for p in pats):
                found.setdefault(mid, md)
    return [f"{m} ({d})" for m, d in sorted(found.items(), key=lambda kv: kv[1])]


if __name__ == "__main__":
    import argparse
    import json

    from boc_db import connect

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--import", dest="path", type=Path, help="the ELEC summary .docx to import")
    ap.add_argument("--contributions", type=Path, help="ELEC's itemized contributions export (.xlsx) to import")
    ap.add_argument("--rematch", action="store_true", help="recompute donor/payee name matches (after new bill lists)")
    ap.add_argument("--force", action="store_true", help="re-import even if this exact file was imported before")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    c = connect()
    if a.path:
        print(json.dumps(store_campaign_document(c, a.path, a.force)))
    if a.contributions:
        print(json.dumps(store_contributions(c, a.contributions, a.force)))
    if a.rematch:
        with c:
            print(json.dumps({src: match_vendors(c, src) for (src,) in c.execute(
                "SELECT DISTINCT source_file FROM campaign_contributions").fetchall()}))
