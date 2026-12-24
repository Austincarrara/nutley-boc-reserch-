"""Everyone the Township's own documents name in a stated role, for the index of names (``people_names``).

``READ_FROM_TEXT`` lists the roles this module adds; the rest of the index comes from tables built elsewhere.

Before this module the index held only people already in a table (donors, filers, owners, appointees). The documents name many more:
lawyers, employees, board members, applicants, speakers, payees, candidates. A name is taken only where the words beside it state the
role, so that a list of children on a team, a memorial plaque or a street isn't read as a person dealing with the Township. Lines about
students, teams and scouts are skipped. Given names are checked against ``reference/first_names.txt`` (U.S. Census, 1990).

A name that looks like a misread or a short form of a commoner one ('Alphonse Petrucco', 'Sal Corvino') is kept, marked with the name it
probably stands for. Nothing is merged on a guess.
"""

from __future__ import annotations

import re
import sqlite3
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

FIRST_NAMES = Path(__file__).resolve().parent / "reference" / "first_names.txt"
TOWNSHIP, OUTSIDE = "township_record", "outside_record"

_CAP = r"(?:[A-Z][a-z]+|[A-Z]{2,})"
_LAST = r"(?:(?:Mc|Mac|Mc |De |Di |Del |La |Le |Van |Von |St\. |O['\u2019]|D['\u2019]|DE |DI |MC|O'|D')?(?:[A-Z][a-z]{2,}(?:[A-Z][a-z]+)?|[A-Z]{3,})(?:-[A-Z][a-z]+)?)"
NAME = rf"{_CAP}(?: [A-Z]\.?){{0,2}} {_LAST}(?:,? (?:Jr|Sr|JR|SR|III|II|IV)\b\.?)?"
_MR = r"(?:(?:Mr|Ms|Mrs|Miss|Dr)\.? ?)?"
_STAFF = (r"(?:(?:Acting|Interim|Deputy|Assistant|Asst\.?|Township|Municipal|Police|Fire|Chief|Tax|Health|Construction|Zoning|Code|Senior|Public|Recreation|"
          r"Court|Qualified|Purchasing|Financial|Finance|Library|Building|Plumbing|Electrical|Nutley|Certified|Affordable|Housing|Enforcement) )*"
          r"(?:Chief|Captain|Lieutenant|Sergeant|Detective|Officer|Firefighter|Clerk|Collector|Assessor|Engineer|Planner|Administrator|Auditor|"
          r"Treasurer|Superintendent|Registrar|Judge|Prosecutor|Defender|Attorney|Magistrate|Inspector|Official|Director|Coordinator|Agent|Physician|Nurse|"
          r"Librarian|Lt\.|Sgt\.|Capt\.|Det\.|Ptl\.|Patrolman|Forester|Actuary)")
READ_FROM_TEXT = ("Township officer or employee", "appointed by the Board", "member of a Township board", "secretary of a Township board",
                  "candidate for commissioner", "commissioner or mayor (roster since 1912)", "lawyer", "engineer, planner or accountant",
                  "officer of a business or organisation", "person with a title, employer not stated", "named as land-use applicant",
                  "party to a lawsuit", "paid by the Township", "speaker at a public meeting", "transcriber of the Board's meetings")
_BOARDISH = {"planning_board", "other_board"}

# capacity, the words that state it, the document types it is read from (None: all). Group 'n' is the name.
_ROLES: tuple[tuple[str, str, set[str] | None], ...] = (
    ("lawyer", rf"(?P<n>{NAME}),? (?:Esq\b|ESQ\b|Esquire\b)", None),
    ("engineer, planner or accountant", rf"(?P<n>{NAME}),? (?:P\.?E\.?|P\.?P\.?|A\.?I\.?C\.?P\.?|CPA|C\.P\.A\.?|RMA|PLS|P\.L\.S\.?|AIA|LSRP|CME)(?=[ ,;.)])", None),
    ("officer of a business or organisation", rf"(?P<n>{NAME}),? (?:the )?(?:Vice[- ]President|President|Managing Member|Managing Partner|Managing Director|Owner|"
     r"Co-Owner|Principal|Chief Executive Officer|CEO|General Manager|Executive Director)\b", None),
    ("Township officer or employee", rf"\b{_STAFF},? {_MR}(?P<n>{NAME})", None),
    ("Township officer or employee", rf"(?P<n>{NAME}),? (?:(?:RMC|CMC|CTC|QPA|CMFO|CFO|MMC)[,/ ]+)*(?:the |our |as )?{_STAFF}\b", None),
    ("Township officer or employee", rf"(?P<n>{NAME}),? (?:is|was|has been) (?:currently )?employed (?:by|in|with) the (?:Township|Department|Division)", None),
    ("appointed by the Board", rf"\b(?:re)?appoint(?:s|ed|ing|ment of)? (?:of )?{_MR}(?P<n>{NAME})", None),
    ("appointed by the Board", rf"(?P<n>{NAME}),? (?:be and (?:is|are) hereby|be|is hereby|is|was) (?:re)?appointed", None),
    ("member of a Township board", rf"\b(?:made|seconded|read|offered|moved) by {_MR}(?P<n>{NAME})", _BOARDISH),
    ("named as land-use applicant", rf"\bApplicants?: {_MR}(?P<n>{NAME})(?!,? (?:LLC|Inc|Corp))", _BOARDISH),
    ("speaker at a public meeting", rf"\b(?:[Mm]y name is|[Mm]y name's|[Tt]his is|I'm|I am) (?P<n>{NAME})(?=[,. ])", {"minutes"} | _BOARDISH),
    ("speaker at a public meeting", rf"(?P<n>{NAME}),? (?:of )?\d{{1,4}} (?:[A-Z][a-z]+ ){{1,3}}(?:Street|Avenue|Ave|Road|Place|Drive|Terrace|Court|Lane)\b[^.]{{0,60}}?"
     r"(?:asked|stated|questioned|spoke|said|expressed|commented|had a question|testified)", _BOARDISH),
    ("Township officer or employee", rf"\b(?:Submitted|Prepared) [Bb]y:? {_MR}(?P<n>{NAME})", {"report"}),
    ("secretary of a Township board", rf"\b[Rr]espectfully ?[Ss]ubmitted,? {_MR}(?P<n>{NAME}?)(?= Min ?utes|,|$| [a-z])", _BOARDISH),
    ("transcriber of the Board's meetings", rf"\bI, (?P<n>{NAME}),? (?:court-approved transcriber, )?(?:do )?(?:hereby )?certify that the (?:foregoing|above)", {"minutes"}),
    ("engineer, planner or accountant", rf"(?P<n>{NAME}),? (?:Architect|Professional Engineer|Land Surveyor)\b", _BOARDISH),
    ("party to a lawsuit", rf"(?P<n>{NAME}),? (?:et al\.?,? )?(?:v|vs|versus)\.? (?:the )?(?:Township of Nutley|Nutley|Board of Commissioners)", None),
)
_COMPILED = [(cap, re.compile(rx), types) for cap, rx, types in _ROLES]

_CHILDREN = re.compile(r"(?i)\b(?:students?|grade|scouts?|troop|cheerlead\w*|varsity|junior varsity|teammates|teams?|roster|players?|essay|scholarships?|valedictorian|"
                       r"youth|little league|kindergarten|pupils?|captains? of the|class of|champions?\w*)\b")
_YOUNG_SPEAKER = re.compile(r"(?i)\byears? old\b|\bhigh school\b|\b(?:senior|junior|sophomore|freshman) (?:in|at)\b|\bschool\b.{0,40}\b(?:grade|class)\b|"
                            r"\bmy (?:mom|dad|teacher)\b")
_NO_NAME = re.compile(r"(?i)q(?!u)|^(?!sch|str|chr|scr|spr|thr|phr|shr|sph|spl|krz|szc|prz|chl|schw|mc)[bcdfghjklmnpqrstvwxz]{3}|^[^aeiouy]+$|([a-z])\1\1")     # a misread
_SENSITIVE = re.compile(r"(?i)\bhandicap\w*|\bdisab\w+|\bvictims?\b|\bmedical (?:leave|condition)|\bdonat\w+ sick|\bsick (?:days?|leave)")
_NOT_LAST = set("""street avenue road place drive court lane way terrace park township nutley county essex board school field hall center building company inc llc corp
corporation associates group firm insurance bank church foundation award commissioner commissioners mayor clerk act law resolution ordinance state jersey new york
department committee association club society services service property block lot plan project the for from to and with was has had will have shall you this that are who
which also not but they there when east west north south january february march april may june july august september october november december monday tuesday
wednesday thursday friday saturday sunday municipal public introduced seconded construction contracting contractors engineering electric paving fund trust estate
family middle high university college hospital medical yes aye nay abstain absent present date signature page record vote deputy chief captain lieutenant sergeant
sons brothers realty enterprises officer attorney judge engineer collector assessor treasurer director superintendent administrator inspector prosecutor
defender planner auditor secretary member financial finance police fire tax health zoning code recreation parks works affairs safety revenue notice ledger list
central business systems auto towing motors printing tire investors half nursery asphalt automotive elctric floors materials roofing signs salt plumbing pending realt spring fit ellen ann beth lou washington luther esq esquire principal interest payable owner president council certified annual water sewer library""".split())
_NOT_FIRST = {"may", "august", "april", "june", "see", "an", "so", "my", "in", "the", "long", "many", "much", "young", "son", "golden", "royal", "park", "major", "king",
              "prince", "grant", "chase", "van", "le", "del", "do", "ha", "pa", "fe", "mi", "se", "su", "ma", "lu", "na", "ta", "yi", "ka", "page", "rich", "love", "sunny",
              "sunday", "america", "jersey", "china", "india", "asia", "paris", "london", "madison", "washington", "lincoln", "jefferson", "clinton", "delta", "spring",
              "center", "minor", "summer", "autumn", "winter", "loan", "numbers", "min", "maple", "cherry", "bee", "star", "santa", "world", "general", "north", "west",
              "east", "south", "early", "price", "senior", "junior", "hunter", "marine", "essex", "sun", "art", "dot", "dell", "cara", "honey", "clifton", "glen", "bell"}
_NICK = [g.split() for g in ("al alphonse albert alfred", "sal salvatore", "tom thomas", "joe joseph", "jim james", "bill william", "bob robert", "mike michael",
         "tony anthony", "steve steven stephen", "dave david", "dan daniel", "pat patrick patricia pasquale", "chris christopher christine", "gene eugene", "ray raymond",
         "ed edward edmund", "rich richard", "dick richard", "frank francis", "matt matthew", "nick nicholas", "ann anna", "sue susan suzanne", "kathy kathleen", "greg gregory",
         "ken kenneth", "ron ronald", "don donald", "jeff jeffrey", "andy andrew", "phil philip phillip", "vince vincent", "lou louis", "charlie charles", "larry lawrence",
         "jon jonathan", "sam samuel", "deb debra deborah", "jen jennifer", "liz elizabeth", "pete peter", "tim timothy", "jack john")]


@lru_cache(maxsize=1)
def first_names() -> frozenset[str]:
    return frozenset(FIRST_NAMES.read_text().split()) - _NOT_FIRST


@lru_cache(maxsize=None)
def _ordinary(word: str) -> bool:
    """An ordinary word, or a misread of a long one: 'conslruction'."""
    return word in _NOT_LAST or len(word) >= 8 and any(len(x) >= 8 and _close(word, x) for x in _NOT_LAST)


def full_name(text: str) -> str:
    """The name if it reads as a person's: a listed given name and a surname that isn't an ordinary word; else ''."""
    w = re.findall(r"[A-Za-z'\u2019\-]+", re.sub(r"(?i),? (?:jr|sr|ii|iii|iv)\b\.?$", "", re.sub(r"-(?:Vice)?Chair\w*$", "", text)))
    if len(w) < 2 or w[0].lower() not in first_names() or _ordinary(w[-1].lower().strip("'\u2019")) or _NO_NAME.search(w[-1]) or w[0].lower() == w[-1].lower():
        return ""
    if w[0].isupper() != w[-1].isupper() and not re.match(r"(?:Mc|Mac|De|Di|La|O'|D')", w[-1]):
        return ""
    return re.sub(r"\s+", " ", re.sub(r"-(?:Vice)?Chair\w*$", "", text)).strip(" ,")


_PRESENT = re.compile(r"\b(?:PRESENT|Present|Members Present|MEMBERS PRESENT) ?: (.{10,900}?)(?=(?i:excused|absent|also|late|staff|guests?)\b|\* ?\*|\. | 1\. )")      # a board's attendance line


def roles_on(text: str, document_type: str) -> list[tuple[str, str, str]]:
    """(name, capacity, the words that state it) for every person a page names in a stated role."""
    flat, out = re.sub(r"\s+", " ", text or ""), []
    for capacity, rx, types in _COMPILED:
        if types and document_type not in types:
            continue
        for m in rx.finditer(flat):
            if capacity == "Township officer or employee" and "employed" not in m[0]:
                capacity_here = _whose_title(m[0], document_type, flat[m.end(): m.end() + 40], flat[max(0, m.start() - 80): m.start()])
            elif capacity == "appointed by the Board" and re.match(r" (?:to|as an?) .{0,40}(?:Police|Fire|Dispatcher)", flat[m.end(): m.end() + 70]):
                capacity_here = "Township officer or employee"
            else:
                capacity_here = capacity
            around = flat[max(0, m.start() - 160): m.end() + 160]
            if capacity == "speaker at a public meeting" and _YOUNG_SPEAKER.search(flat[max(0, m.start() - 250): m.end() + 450]):
                continue                                    # may be a child
            if capacity_here and (name := full_name(m["n"])) and not _CHILDREN.search(around) and not _SENSITIVE.search(around):
                words = m[0] if capacity not in ("speaker at a public meeting", "named as land-use applicant") else ""       # may carry a home address
                out.append((name, capacity_here, words))
    if document_type in _BOARDISH and (m := _PRESENT.search(flat)):
        listed = re.split(r",(?! ?(?:Jr|Sr|Esq))", m[1])
        if len(listed) < 3:                                 # a column of names, read without commas
            listed = [x[0] for x in re.finditer(NAME, m[1])]
        for one in listed:
            if (hit := re.fullmatch(rf"(?:(?:Chairman|Vice Chairman|Chair|Mr|Ms|Mrs|Dr)\.? )?({NAME})", one.strip())) and (name := full_name(hit[1])):
                out.append((name, "member of a Township board", "listed as present"))
    return out


_ELSEWHERE = re.compile(r"\b(?:Belleville|Bloomfield|Clifton|Newark|Montclair|Passaic|Lyndhurst|Glen Ridge|Essex County|County of Essex|Verona|Livingston)\b(?! (?:Avenue|Ave|Street))")


def _whose_title(words: str, document_type: str, after: str, before: str = "") -> str:
    """A title is the Township's only if the words say so: 'Township Engineer', 'Tax Collector', 'Firefighter'. 'Engineer', 'Attorney' and
    'Director' alone can be an applicant's professional or another body's officer."""
    if re.match(r",? (?:Esq|P\.?E\b|P\.?P\b|AIA)", after):
        return ""
    if (_ELSEWHERE.search(before) or re.match(r",? (?:of|from) (?:the )?(?:Township of )?" + _ELSEWHERE.pattern, after)) and "Nutley" not in before + words:          # 'Belleville Police Chief'
        return "person with a title, employer not stated"
    if re.match(r".{0,30}\b(?:Schools?|Board of Ed|Education)\b", after) or "Superintendent" in words and "School" in after:
        return "person with a title, employer not stated"
    if re.search(r"\b(?:Township|Municipal|Nutley|our|Tax|Court|Firefighter|Fire|Police|Detective|Patrolman|Ptl|Code|Construction|Registrar|Purchasing)\b|^(?:Submitted|Prepared)", words):
        return "Township officer or employee"
    if document_type not in _BOARDISH and re.search(r"\b(?:Clerk|Captain|Lieutenant|Sergeant|Officer|Inspector|Chief|Lt|Sgt|Capt|Det)\b", words):
        return "Township officer or employee"
    return "person with a title, employer not stated"


def _page_roles(row: tuple) -> list[tuple]:
    src, page, text, kind, day = row
    return [(name, capacity, words, src, page, day) for name, capacity, words in roles_on(text, kind)]


def _close(a: str, b: str) -> bool:
    """At most one letter added, dropped or changed (two in a long word)."""
    limit = 2 if min(len(a), len(b)) >= 8 else 1 if min(len(a), len(b)) >= 4 else 0
    if abs(len(a) - len(b)) > limit:
        return False
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1] <= limit


def _short_of(a: str, b: str) -> bool:
    """'sal' for 'salvatore': the first is the short form in a group. 'christopher' and 'christine' share one but aren't each other."""
    return any(g[0] == a and b in g[1:] for g in _NICK)


def probably(key: str, counts: Counter, by_last: dict[str, set[str]], by_first: dict[str, set[str]]) -> str:
    """The commoner name this one probably misspells or shortens: 'alphonse petrucco' -> 'alphonse petracco'; '' if none."""
    first, last = key.split()
    n = counts[key]
    longer = [k for k in by_last[last] if _short_of(first, k.split()[0])]
    short = longer if len(longer) == 1 else []                      # 'Chris Vogt' could be Christine or Christopher: left alone
    typo = [k for k in by_first[first] if k != key and counts[k] >= 4 * n and (
        _close(last, k.split()[1]) or last in (k.split()[1] + "and", k.split()[1] + "aslong"))]
    return max(short or typo, key=lambda k: counts[k], default="")


def applicants(printed: str) -> list[str]:
    """The people in an applicant line: 'Mr. & Mrs. John and Jessica Nugent' is two; a lawyer, a firm or 'Mr. and Mrs. Sen' is none."""
    if re.search(r"(?i)\bEsq\b|\bLLC|\bInc\b|\bCorp|Realty|Propert|Associates|Church|School|Bureau", printed):
        return []
    plain = re.sub(r"(?i)\b(?:Mrs?|Ms|Dr|Rev|Reverend)\b\.?", " ", printed)
    parts = [re.sub(r"\s+", " ", p).strip(" ,&") for p in re.split(r"(?i)\s+and\s+|&|/|,", plain)]
    parts = [p for p in parts if p]
    last = parts[-1].split()[-1] if parts else ""
    return [name for p in parts if (name := full_name(p if " " in p else f"{p} {last}")) and len(name.split()) > 1]


def people_in_records(conn: sqlite3.Connection, person_key, known: Counter | None = None) -> list[dict]:
    """One row for each person and capacity: the first page that states it, how many meetings or files do, and the dates they span. ``known``:
    people already in the index, against whom misspellings are checked too."""
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    found: dict[tuple[str, str], list[tuple]] = defaultdict(list)
    spelled: dict[str, Counter] = defaultdict(Counter)

    def add(name: str, capacity: str, words: str, src: str, page: int | None, day: str | None, source: str = TOWNSHIP) -> None:
        if key := person_key(name):
            found[key, capacity].append((day or "9999", src, page, words, source))
            spelled[key][name.title() if name.isupper() else name] += 1

    if {"pages", "processed_files"} <= have:
        rows: list[tuple] = []
        for src, page, text, kind, day in conn.execute(
                "SELECT p.source_file, p.page_number, p.text, f.document_type, f.meeting_date FROM pages p JOIN processed_files f USING (source_file) "
                "WHERE f.document_type NOT IN ('law', 'bill_list') AND p.source_file NOT LIKE 'outside%'"):
            rows.append((src, page, text, kind, day))
        if len(rows) > 5000:                                        # about a minute on one core
            with ProcessPoolExecutor(max_workers=3) as pool:
                read = list(pool.map(_page_roles, rows, chunksize=400))
        else:
            read = [_page_roles(r) for r in rows]
        for one in read:
            for hit in one:
                add(*hit)
    if "audit_officials" in have:
        for name, title, src, page, year in conn.execute("SELECT name, title, source_file, page_number, audit_year FROM audit_officials"):
            if full_name(re.sub(r"^Dr\.? ", "", name)):
                add(re.sub(r"^Dr\.? ", "", name), "Township officer or employee", re.split(r" There is ", title or "")[0], src, page, f"{year}-12-31")
    if "zoning_entries" in have:
        for names, src, page, day, outcome, address in conn.execute(
                "SELECT applicant, source_file, page_number, meeting_date, outcome, address FROM zoning_entries WHERE applicant IS NOT NULL UNION ALL "
                "SELECT client, source_file, page_number, meeting_date, outcome, address FROM zoning_entries WHERE client IS NOT NULL"):
            for name in applicants(names):
                add(name, "named as land-use applicant", "", src, page, day)
    if "township_roster" in have:
        for name, position, years, src, year in conn.execute("SELECT name, position, years, source_file, first_year FROM township_roster"):
            add(re.sub(r"^Dr\.? ", "", name), "commissioner or mayor (roster since 1912)", f"{years or ''}".strip(), src, 1, f"{year}-01-01" if year else None)
    if "election_results" in have:
        for name, day, votes in conn.execute("SELECT candidate, election_date, votes FROM election_results"):
            plain = re.sub(r"\s+", " ", re.sub(r"'[^']*'|^Dr\.? ", "", name)).strip()
            add(plain, "candidate for commissioner", f"{votes} votes", f"Essex County Clerk, results of {day}", None, day, OUTSIDE)
    if "payments" in have:
        paid: dict[str, list] = defaultdict(list)
        listed = set(known or {}) | {k for k, _ in found}
        for vendor, amount, src, page, day in conn.execute("SELECT vendor, amount, source_file, page_number, meeting_date FROM payments"):
            vendor = (vendor or "").strip()
            on_file = person_key(vendor) in listed                  # 'Natale Ferrara': a given name the Census list lacks
            if re.fullmatch(NAME, vendor) and (name := vendor if on_file else full_name(vendor)):
                paid[person_key(name)].append((name, amount, src, page, day))
        for rows in paid.values():
            total = sum(r[1] for r in rows)
            if total >= 1000:                                   # below this, mostly refunds of recreation fees
                for name, _, src, page, day in rows:
                    add(name, "paid by the Township", f"${total:,.2f} on the bill lists since 2016", src, page, day)

    counts = Counter()
    for (key, _), rows in found.items():
        counts[key] += len({r[1] for r in rows})
    for key, n in (known or {}).items():
        counts[key] += n
    by_last, by_first = defaultdict(set), defaultdict(set)
    for key in counts:
        by_first[key.split()[0]].add(key)
        by_last[key.split()[1]].add(key)
    out = []
    for (key, capacity), rows in sorted(found.items()):
        rows.sort(key=lambda r: (r[0], r[1], r[2] or 0))
        day, src, page, words, source = rows[0]
        days = sorted({r[0] for r in rows if r[0] != "9999"})
        span = "" if not days else f"{days[0]}" if len(days) == 1 else f"{days[0]} to {days[-1]}, {len(days)} dates"
        same = probably(key, counts, by_last, by_first)
        note = f"probably {same.title()}" if same else ""
        out.append(dict(name=spelled[key].most_common(1)[0][0], person_key=key, capacity=capacity, source_file=src, page_number=page, document_type=source,
                        detail="; ".join(x for x in (words[:160], span, note) if x), files=len({r[1] for r in rows}), variant_of=same))
    return out
