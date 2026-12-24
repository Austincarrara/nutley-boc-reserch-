"""Financial Disclosure Statements (Local Government Ethics Law, N.J.S.A. 40A:9-22.6) downloaded by the user from
the Division of Local Government Services' public FDS search and supplied as PDFs: an outside record, kept apart
from Township documents.

A downloaded PDF holds one or more statements. Only statements in which the filer lists a position with Nutley
Township are kept; a file holding none (a statewide search on a surname) is recorded as checked and nothing else.
A statement found in two files (same FDS number) is stored once.

Stored as printed: the spouse's name (Section I, ``disclosure_statements.spouse_name``) and every named source of income,
fees or gifts and business interest (``disclosure_items.name``), with whose it is.

Never stored: the dependent-name column, a person's name on a line marked Dependent, and addresses (the public download
prints "Temporarily redacted ..." under Daniel's Law, P.L. 2021, c.371).

``disclosure_items.public_name`` is the same entry with people's names replaced by "[filer's own name]", "[spouse's name]"
or "[private individual]". Reports and CSV exports read that column; ``strip_names`` applies it to a copy of the database
that leaves this computer (the seed committed to the repository).

Usage:
    python boc_disclosures.py FILE.pdf [FILE.pdf ...]   # import; a file already imported (SHA-256) is skipped
    python boc_disclosures.py --dry FILE.pdf             # print what would be stored
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import logging
import re
import sqlite3
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from boc_db import connect

log = logging.getLogger("boc_disclosures")

SCHEMA = """
CREATE TABLE IF NOT EXISTS disclosure_files (
    sha256 TEXT PRIMARY KEY,
    file_name TEXT NOT NULL,          -- the name the user gave the file
    statements INTEGER NOT NULL,      -- statements in the file
    kept INTEGER NOT NULL,            -- statements with a Nutley position (stored once each)
    imported_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS disclosure_statements (
    fds_id TEXT PRIMARY KEY,          -- the number DCA prints at the top right of the statement
    year_of_service INTEGER NOT NULL,
    filed_on TEXT,                    -- the date printed under the number (ISO)
    certified_on TEXT,                -- Section III date (ISO)
    filer TEXT NOT NULL,              -- first, middle and last name as printed
    member_key TEXT,                  -- commissioner key ('KELLY') when the filer is that commissioner
    file_name TEXT NOT NULL,          -- the user's file the statement was read from
    sha256 TEXT NOT NULL,
    page_start INTEGER NOT NULL,
    page_end INTEGER NOT NULL,
    spouse_name TEXT NOT NULL DEFAULT ''  -- first and last name as printed; not for report exports
);
CREATE INDEX IF NOT EXISTS ix_disclosure_member ON disclosure_statements(member_key, year_of_service);
CREATE TABLE IF NOT EXISTS disclosure_positions (
    fds_id TEXT NOT NULL,
    line_no INTEGER NOT NULL,
    entity TEXT NOT NULL,             -- 'Nutley Township - County of Essex'
    agency TEXT NOT NULL,             -- 'Township Of Nutley', 'Planning Board', ...
    position TEXT NOT NULL,           -- 'Commissioner', 'Public Works Director', ...
    term_expires TEXT NOT NULL DEFAULT '',
    page_number INTEGER NOT NULL,
    PRIMARY KEY (fds_id, line_no)
);
CREATE TABLE IF NOT EXISTS disclosure_items (
    fds_id TEXT NOT NULL,
    section TEXT NOT NULL,            -- A income over $2,000 | B fees and honoraria | C gifts | D business interests
                                      -- | E real property in New Jersey
    line_no INTEGER NOT NULL,
    name TEXT NOT NULL,               -- as printed (a person on a Dependent line is masked); E: municipality (county)
    whose TEXT NOT NULL DEFAULT '',   -- Self | Spouse | Dependent | '' (not marked)
    pct_own TEXT NOT NULL DEFAULT '', -- E only, as printed
    none_reported INTEGER NOT NULL,   -- 1 when the line reports NONE
    page_number INTEGER NOT NULL,
    public_name TEXT NOT NULL DEFAULT '',  -- name with people's names masked: what reports and exports print
    PRIMARY KEY (fds_id, section, line_no)
);
CREATE INDEX IF NOT EXISTS ix_disclosure_items_name ON disclosure_items(name);
"""

SECTIONS = {"A": "income over $2,000", "B": "fees and honoraria over $250", "C": "gifts over $400",
            "D": "business interests", "E": "real property in New Jersey"}
MASKS = ("[filer's own name]", "[spouse's name]", "[private individual]")
_BUSINESS = re.compile(
    r"(?i)\b(?:inc|llc|l\.l\.c|llp|lp|l\.p|pc|p\.c|pa|p\.a|pllc|co|corp|corporation|company|companies|group|associates?|"
    r"partners|services?|enterprises|industries|holdings|properties|property|realty|management|investments?|"
    r"securities|bank|trust|fund|funds|insurance|pension|retirement|annuity|social\s+security|township|twp|town|"
    r"borough|city|county|state|board|department|dept|authority|commission|district|schools?|university|college|"
    r"hospital|health|medical|clinic|pharmacy|church|union|local|association|federation|foundation|society|"
    r"institute|agency|systems|solutions|consulting|construction|contractors|engineering|law|offices?|firm|deli|"
    r"restaurant|pizzeria|market|store|shop|center|centre|club|motors|auto|bakery|salon|studio|job|salary|wages|"
    r"rental|rent|income|interest|dividends?|self[-\s]?employed|ira|401k|403b|brokerage|account|irrevocable|estate|"
    r"family|sons|brothers|bros|&|government|treasury|federal|national|american|jersey|nj|ny|usa|us|designs?|"
    r"productions?|studios?|academy|publishing|press|franchise|counseling|advisors?|financial|residential|analytics|"
    r"stadium|theat(?:re|er)|players|repertory|kitchens?|bath|abrasives|mortgage|development|library|travel|"
    r"planners?|architects?|appraisal|fence|pool|spa|detailing|energy|chrysler|jeep|dodge|ford|toyota|honda|"
    r"metal|supply|homes|lakes|pointe|boe|bd|education|support|employer|accountant|consultants?|realtor|teacher|"
    r"stadium|press|media|hair|works|labs?|technologies|tech|international|global|north|south|east|west)\b|&")
_NONE = re.compile(r"(?i)^\s*(?:none|n/?a|no|not\s+applica\w*|no\s+(?:gifts?|income|fees?|honorari\w*|business\w*|"
                   r"property|interests?)|nothing(?:\s+to\s+report)?)\s*\.?\s*$")
# Common given names, for names the ELEC list lacks ('Katherine ...'): a two-to-four-word entry beginning with one,
# and no business word, is read as a person's name.
_GIVEN = frozenset("""
AARON ADAM ALAN ALBERT ALEXANDER ALEXANDRA ALFRED ALICE ALLISON AMANDA AMY ANDREA ANDREW ANGELA ANITA ANN ANNA ANNE
ANNETTE ANTHONY ANTOINETTE ARLENE ARTHUR BARBARA BARRY BEATRICE BENJAMIN BERNARD BETH BETTY BEVERLY BONNIE BRADLEY
BRENDA BRIAN BRUCE CAROL CAROLINE CAROLYN CATHERINE CHARLES CHARLOTTE CHERYL CHRISTINA CHRISTINE CHRISTOPHER CINDY
CLAIRE CONNIE CYNTHIA DANA DANIEL DANIELLE DAVID DEBORAH DEBRA DENISE DENNIS DIANA DIANE DOMINIC DONALD DONNA DORIS
DOROTHY DOUGLAS EDWARD EILEEN ELAINE ELIZABETH ELLEN EMILY ERIC ERIN EUGENE EVELYN FRANCES FRANCIS FRANK FRED
FREDERICK GAIL GARY GEORGE GERALD GERARD GINA GLENN GLORIA GRACE GREGORY HAROLD HEATHER HELEN HENRY HOWARD IRENE
JACK JACQUELINE JAMES JANE JANET JANICE JASON JEAN JEFFREY JENNIFER JEROME JESSICA JILL JOAN JOANNE JOHN JOSEPH
JOSEPHINE JOYCE JUDITH JUDY JULIA JULIE KAREN KATHERINE KATHLEEN KATHRYN KATHY KEITH KELLY KENNETH KEVIN KIMBERLY
LARRY LAURA LAUREN LAWRENCE LEONARD LINDA LISA LOIS LORI LOUIS LOUISE LYNN MARGARET MARIA MARIE MARILYN MARK MARTHA
MARTIN MARY MATTHEW MAUREEN MELISSA MICHAEL MICHELE MICHELLE MILDRED NANCY NICHOLAS NICOLE NORMA PAMELA PATRICIA
PATRICK PAUL PAULA PETER PHILIP PHYLLIS RACHEL RALPH RAYMOND REBECCA RICHARD RITA ROBERT ROBIN RONALD ROSA ROSANNA
ROSE ROSEMARY RUTH RYAN SALVATORE SAMUEL SANDRA SARA SARAH SCOTT SHARON SHIRLEY STEPHANIE STEPHEN STEVEN SUSAN
TERESA THERESA THOMAS TIMOTHY TINA TODD VALERIE VICTOR VICTORIA VINCENT VIRGINIA WALTER WAYNE WILLIAM
""".split())
_SUFFIX = frozenset({"JR", "SR", "II", "III", "IV", "ESQ", "DPM", "MD", "DDS", "DMD", "CPA", "PHD", "RN", "DO", "DC"})
_TOKEN = re.compile(r"\S+(?:\s\S+)*")   # a run of text with no two spaces in a row
_STATEMENT_START = re.compile(r"^State of New Jersey\s+Local Government Ethics Law", re.M)


@dataclass
class Row:
    line_no: int
    cells: dict[str, str]
    page: int
    colpos: dict[str, int] = field(default_factory=dict)   # where each cell starts on the row's first line


@dataclass
class Statement:
    fds_id: str
    year: int
    filed_on: str | None
    first: str
    middle: str
    last: str
    suffix: str
    spouse: tuple[str, str] = ("", "")
    certified_on: str | None = None
    page_start: int = 0
    page_end: int = 0
    positions: list[Row] = field(default_factory=list)
    items: dict[str, list[Row]] = field(default_factory=dict)

    @property
    def filer(self) -> str:
        return " ".join(p for p in (self.first, self.middle, self.last, self.suffix) if p)

    @property
    def spouse_name(self) -> str:
        """The spouse's name, or '' when the form lists none (an empty box reads as its label, 'Suffix:')."""
        parts = [re.sub(r"(?i)\bsuffix:.*$", "", p).strip() for p in self.spouse]
        return " ".join(p for p in parts if re.search(r"[A-Za-z]", p) and not _NONE.match(p) and p.lower() != "na")

    def nutley_positions(self) -> list[Row]:
        return [p for p in self.positions if re.search(r"(?i)nutley", p.cells.get("entity", "") + " "
                                                       + p.cells.get("agency", ""))]


def _iso(d: str | None) -> str | None:
    if not d:
        return None
    try:
        return dt.datetime.strptime(d.strip(), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return None


def pdf_pages(path: Path) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
    pages = out.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def _columns(header: str, labels: list[tuple[str, str]]) -> list[tuple[int, str]]:
    """(start column, key) for each label found on a table's header line."""
    cols = []
    for label, key in labels:
        i = header.find(label)
        if i >= 0:
            cols.append((i, key))
    return sorted(cols)


def _cells(line: str, cols: list[tuple[int, str]]) -> tuple[int | None, dict[str, str]]:
    """Split a layout line into the table's columns: each run of text (separated by 2+ spaces) goes to the last
    column starting at or before it (3 columns of slack for centred values). A leading row number is returned."""
    num = None
    m = re.match(r"^\s*(\d{1,3})\s{2,}", line)
    rest_from = 0
    if m and (not cols or m.end(1) < cols[0][0] + 1):
        num, rest_from = int(m.group(1)), m.end()
    cells: dict[str, str] = {}
    for t in _TOKEN.finditer(line[rest_from:]):
        start = t.start() + rest_from
        key = None
        for c, k in cols:
            if c <= start + 3:
                key = k
        if key is None:
            key = cols[0][1]
        cells[key] = (cells.get(key, "") + " " + t.group(0)).strip()
    return num, cells


_WHOSE_TOKEN = re.compile(r"(?i)^(?:self|spouse|joint|dependent)$")
_ADDRESS_TOKEN = re.compile(r"(?i)^(?:temporarily\s+redacted|compliance\s+with|daniel['’]s\s+law|exempt\s+from)")


def _item_row(line: str, section: str) -> tuple[int | None, dict[str, str], dict[str, int]]:
    """A Section II row read by what its cells hold, not by the header's columns (a page break can move the
    columns, and the header is not printed again): the redaction notice is the address, 'Self'/'Spouse'/'Joint'/
    'Dependent' is whose, anything after it the dependent's name, a percentage in E the share owned; the first
    other cell is the name. Returns (row number or None, cells, start column of each cell)."""
    toks = [(m.start(), m.group(0)) for m in _TOKEN.finditer(line)]
    num = None
    if toks and re.fullmatch(r"\d{1,3}", toks[0][1]) and len(toks) > 1:
        num = int(toks[0][1])
        toks = toks[1:]
    cells: dict[str, str] = {}
    pos: dict[str, int] = {}
    after_whose = False
    for start, t in toks:
        if after_whose:
            key = "dependent"
        elif _WHOSE_TOKEN.match(t):
            key, after_whose = "whose", True
        elif _ADDRESS_TOKEN.match(t):
            key = "address"
        elif section == "E" and "name" in cells and re.fullmatch(r"\d{1,3}(?:\.\d+)?\s*%?", t):
            key = "pct"
        elif "name" not in cells:
            key = "name"
        else:
            key = "address" if "address" not in cells else "other"
        cells[key] = (cells.get(key, "") + " " + t).strip()
        pos.setdefault(key, start)
    return num, cells, pos


def _continue_row(row: Row, line: str) -> None:
    """A wrapped line of a row: each piece joins the cell starting nearest to it on the row's first line."""
    for m in _TOKEN.finditer(line):
        if not row.colpos:
            return
        key = min(row.colpos, key=lambda k: abs(row.colpos[k] - m.start()))
        if _ADDRESS_TOKEN.match(m.group(0)):
            key = "address"
        row.cells[key] = (row.cells.get(key, "") + " " + m.group(0)).strip()


_POS_LABELS = [("Entity", "entity"), ("Agency/Board", "agency"), ("Position Held", "position"),
               ("Term Expires", "term")]
_ITEM_LABELS = [("Name", "name"), ("Address", "address"), ("Self/Spouse", "whose"), ("Dependent Name", "dependent")]
_PROP_LABELS = [("Municipality/County", "name"), ("Block", "block"), ("Lot", "lot"), ("Qual.", "qual"),
                ("Address", "address"), ("% Own", "pct"), ("Self/Spouse", "whose"), ("Dependent Name", "dependent")]


def parse_statements(pages: list[str]) -> list[Statement]:
    """Every statement in a downloaded FDS PDF (layout text, one string per page)."""
    out: list[Statement] = []
    cur: Statement | None = None
    table: str | None = None          # 'positions' | 'A'..'E' | None
    cols: list[tuple[int, str]] = []
    row: Row | None = None
    lines_left_in_header = 0
    for pn, page in enumerate(pages, 1):
        lines = page.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            i += 1
            if _STATEMENT_START.match(line.strip()):
                head = "\n".join(lines[i - 1:i + 8])
                year = re.search(r"Financial Disclosure Statement\s+(\d{4})", head)
                fid = re.search(r"(?m)^\s{20,}(\d{5,8})\s*$", head)
                filed = re.search(r"(?m)^\s*(\d{2}/\d{2}/\d{4})\s*$", head)
                cur = Statement(fid.group(1) if fid else "", int(year.group(1)) if year else 0,
                                _iso(filed.group(1)) if filed else None, "", "", "", "", page_start=pn, page_end=pn)
                out.append(cur)
                table, cols, row = None, [], None
                continue
            if cur is None:
                continue
            cur.page_end = pn
            s = line.strip()
            nm = re.match(r"First Name:\s*(.*?)\s{2,}Middle:\s*(.*?)\s{2,}Last Name:\s*(.*?)(?:\s{2,}Suffix:\s*(.*))?$", s)
            if nm:
                if not cur.first and not cur.last:
                    cur.first, cur.middle, cur.last, cur.suffix = (g.strip() if g else "" for g in nm.groups())
                else:
                    cur.spouse = (nm.group(1).strip(), nm.group(3).strip())
                continue
            if re.match(r"Middle:|Last Name:", s):
                continue
            if s.startswith("Entity") and "Position Held" in s:
                table, cols, row = "positions", _columns(line, _POS_LABELS), None
                continue
            sec = re.match(r"^([A-F])\.\s", s)
            if sec:
                table, cols, row = (sec.group(1) if sec.group(1) != "F" else None), [], None
                continue
            if table in ("A", "B", "C", "D") and s.startswith("Name") and "Address" in s:
                cols = _columns(line, _ITEM_LABELS)
                continue
            if table == "E" and s.startswith("Municipality/County"):
                cols = _columns(line, _PROP_LABELS)
                continue
            if re.match(r"\*\s*=|Section (?:II|III)\b", s) or s.startswith(("Section II", "Section III")):
                if s.startswith("Section III"):
                    table = None
                if table == "positions":
                    table = None
                row = None
                continue
            cert = re.match(r"Date:\s*(\d{2}/\d{2}/\d{4})\s+Name:", s)
            if cert:
                cur.certified_on = _iso(cert.group(1))
                continue
            if not table or not s:
                continue
            if table == "positions":
                if not cols:
                    continue
                num, cells = _cells(line, cols)
                if num is not None:
                    row = Row(num, cells, pn)
                    cur.positions.append(row)
                elif row is not None:
                    for k, v in cells.items():
                        row.cells[k] = (row.cells.get(k, "") + " " + v).strip()
                continue
            if re.match(r"(?:Name\s{2,}Address|Municipality/County)\b", s):
                continue
            num, cells, pos = _item_row(line, table)
            if num is not None:
                row = Row(num, cells, pn, pos)
                cur.items.setdefault(table, []).append(row)
            elif row is not None and cur.items.get(table) and row is cur.items[table][-1]:
                _continue_row(row, line)
    return [s for s in out if s.fds_id]


def first_names(conn: sqlite3.Connection) -> set[str]:
    """Given names of individual ELEC contributors and of commissioners: a word list for spotting a person's name."""
    names = set()
    try:
        for (n,) in conn.execute("SELECT contributor FROM campaign_contributions WHERE is_individual = 1"):
            w = re.findall(r"[A-Za-z]+", n or "")
            if len(w) >= 2:
                names.add(w[1].upper() if "," in (n or "") else w[0].upper())
    except sqlite3.Error:
        pass
    try:
        for (p,) in conn.execute("SELECT DISTINCT person FROM member_terms"):
            names.add(re.findall(r"[A-Za-z]+", p)[0].upper())
    except sqlite3.Error:
        pass
    return names


_REDACTED = re.compile(r"(?i)\s*Temporarily\s+redacted(?:\s+to(?:\s+ensure(?:\s+compliance(?:\s+with(?:\s+Daniel['’]s"
                       r"(?:\s+Law)?)?)?)?)?)?\s*|\s*\bDaniel['’]s\s+Law\b\s*")
_TITLE = re.compile(r"(?i)^(?:dr|mr|mrs|ms|miss)\.?\s+")


def clean_name(raw: str) -> str:
    """A name cell without the redaction notice that the layout sometimes runs into it."""
    return re.sub(r"\s+", " ", _REDACTED.sub(" ", raw)).strip(" ,;/")


def _person_mask(part: str, st: Statement, given: set[str]) -> str | None:
    """Which person a name is, when it is a person's name; else None."""
    titled = bool(_TITLE.match(part))
    bare = _TITLE.sub("", part)
    if _BUSINESS.search(bare) or _NONE.match(bare):
        return None
    up = [w.strip(".").upper() for w in re.findall(r"[A-Za-z][A-Za-z.'’-]*", bare) if len(w.strip(".")) > 1]
    up = [w for w in up if w not in _SUFFIX]
    if not 2 <= len(up) <= 4 or "AND" in up or "OF" in up:
        return None
    filer = {st.first.upper(), st.last.upper()} - {""}
    spouse = {st.spouse[0].upper(), st.spouse[1].upper()} - {""}
    if {up[0], up[-1]} <= filer:
        return MASKS[0]
    if spouse and {up[0], up[-1]} <= spouse:
        return MASKS[1]
    if titled or up[0] in given or up[0] in _GIVEN or (spouse & set(up)) or (filer & {up[-1]}):
        return MASKS[2]
    return None


def mask(name: str, st: Statement, given: set[str]) -> str:
    """The name as printed, with any person's name in it replaced by which person it is (not who). Entries that
    combine several things ('<name>/Garb Productions/Self-Employed') are checked part by part."""
    name = clean_name(name)
    parts = re.split(r"\s*[/;]\s*", name)
    out = [(_person_mask(p, st, given) or p) for p in parts]
    return "/".join(out) if len(parts) > 1 else out[0]


_WHOSE = {"self": "Self", "spouse": "Spouse", "joint": "Joint", "dependent": "Dependent"}


def whose(cells: dict[str, str]) -> str:
    """Self / Spouse / Joint / Dependent; any other text in the column (a name that ran over) is not kept."""
    said = _WHOSE.get(cells.get("whose", "").strip().lower(), "")
    if said in ("Self", "Spouse", "Joint"):
        return said          # text in the dependent-name column beside an explicit answer ran over from elsewhere
    return "Dependent" if said == "Dependent" or cells.get("dependent") else ""


def commissioner_key(conn: sqlite3.Connection, st: Statement) -> str | None:
    """The member key when the filer is a commissioner in office in the statement's year, by first and last name,
    and lists a Nutley Commissioner, Director or Mayor post."""
    posts = " ".join(p.cells.get("position", "") for p in st.nutley_positions())
    if not re.search(r"(?i)commissioner|director|mayor", posts) or not st.year:
        return None
    for key, person, start, end in conn.execute("SELECT member_key, person, start_date, end_date FROM member_terms"):
        words = re.findall(r"[A-Za-z]+", person or "")
        if not words or key != st.last.upper().replace("’", "'"):
            continue
        if words[0].upper() != st.first.upper():
            continue
        if (start or "0000") <= f"{st.year}-12-31" and (end or "9999") >= f"{st.year}-01-01":
            return key
    return None


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    for table, column in (("disclosure_statements", "spouse_name"), ("disclosure_items", "public_name")):
        if column not in {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
            if column == "public_name":      # rows stored before this column existed held the masked name
                conn.execute("UPDATE disclosure_items SET public_name = name")


def strip_names(conn: sqlite3.Connection) -> None:
    """Reduce a copy of the database to what may be shared: masked names only, no spouse's name."""
    init_schema(conn)
    with conn:
        conn.execute("UPDATE disclosure_statements SET spouse_name = ''")
        conn.execute("UPDATE disclosure_items SET name = public_name")


def store_file(conn: sqlite3.Connection, path: Path, name: str | None = None, force: bool = False) -> dict[str, int]:
    """Import one downloaded FDS PDF. Returns counts."""
    init_schema(conn)
    sha = _file_hash(path)
    name = name or path.name
    if not force and conn.execute("SELECT 1 FROM disclosure_files WHERE sha256 = ?", (sha,)).fetchone():
        return {"skipped_file": 1}
    statements = parse_statements(pdf_pages(path))
    given = first_names(conn)
    stats = {"statements": len(statements), "kept": 0, "already_stored": 0, "positions": 0, "items": 0, "masked": 0}
    with conn:
        for st in statements:
            if not st.nutley_positions():
                continue
            stats["kept"] += 1
            # a statement found in two files keeps the file it was first read from, also when re-imported
            had = conn.execute("SELECT sha256 FROM disclosure_statements WHERE fds_id = ?", (st.fds_id,)).fetchone()
            if had and (not force or had[0] != sha):
                stats["already_stored"] += 1
                continue
            for t in ("disclosure_statements", "disclosure_positions", "disclosure_items"):
                conn.execute(f"DELETE FROM {t} WHERE fds_id = ?", (st.fds_id,))
            conn.execute("INSERT INTO disclosure_statements (fds_id, year_of_service, filed_on, certified_on, filer, "
                         "member_key, file_name, sha256, page_start, page_end, spouse_name) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (st.fds_id, st.year, st.filed_on, st.certified_on, st.filer, commissioner_key(conn, st),
                          name, sha, st.page_start, st.page_end, st.spouse_name))
            for p in st.positions:
                c = p.cells
                conn.execute("INSERT INTO disclosure_positions VALUES (?,?,?,?,?,?,?)",
                             (st.fds_id, p.line_no, c.get("entity", ""), c.get("agency", ""), c.get("position", ""),
                              c.get("term", ""), p.page))
                stats["positions"] += 1
            for sec, rows in st.items.items():
                for r in rows:
                    c = r.cells
                    raw = c.get("name", "")
                    public = mask(raw, st, given) if sec != "E" else clean_name(raw)
                    stats["masked"] += any(m in public for m in MASKS)
                    stored = public if whose(c) == "Dependent" else clean_name(raw)
                    conn.execute("INSERT OR REPLACE INTO disclosure_items (fds_id, section, line_no, name, whose, "
                                 "pct_own, none_reported, page_number, public_name) VALUES (?,?,?,?,?,?,?,?,?)",
                                 (st.fds_id, sec, r.line_no, stored, whose(c), c.get("pct", "") if sec == "E" else "",
                                  int(bool(_NONE.match(clean_name(raw)))), r.page, public))
                    stats["items"] += 1
        conn.execute("INSERT OR REPLACE INTO disclosure_files VALUES (?,?,?,?,?)",
                     (sha, name, len(statements), stats["kept"], dt.datetime.now().isoformat(timespec="seconds")))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--dry", action="store_true", help="print what would be stored")
    ap.add_argument("--force", action="store_true", help="re-import a file already imported")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    conn = connect()
    if args.dry:
        given = first_names(conn)
        for f in args.files:
            sts = parse_statements(pdf_pages(f))
            print(f"== {f.name}: {len(sts)} statements, {sum(bool(s.nutley_positions()) for s in sts)} with a "
                  "Nutley position")
            for st in sts:
                if not st.nutley_positions():
                    continue
                print(f"  FDS {st.fds_id} {st.year} filed {st.filed_on} | {st.filer} | key={commissioner_key(conn, st)}"
                      f" | pp.{st.page_start}-{st.page_end}")
                for p in st.positions:
                    print("     POS", p.line_no, p.cells)
                for sec, rows in sorted(st.items.items()):
                    for r in rows:
                        raw = r.cells.get("name", "")
                        print(f"     {sec}{r.line_no} p.{r.page}", (mask(raw, st, given) if sec != "E" else
                                                                     clean_name(raw)), "|", whose(r.cells),
                              r.cells.get("pct", ""))
        return
    for f in args.files:
        print(f.name, store_file(conn, f, force=args.force))


if __name__ == "__main__":
    main()
