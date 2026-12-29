"""Question-answering agent over the Nutley Board of Commissioners records.

Pipeline for each question:

1. **Route** to ``SQL_VOTES`` (counts, tallies, who voted how), ``RAG_DOCS`` (text,
   discussion, reasons, law) or ``BOTH``.
2. **Gather evidence**: read-only SQL over the vote ledger and/or hybrid retrieval
   (FTS5 + Chroma) over document chunks, including meeting-recording transcripts.
3. **Draft** an answer in which every claim carries a citation (source_file, page_number,
   verbatim quote; for a recording, also the URL and timestamp) or the exact read-only SQL
   that supports it. Nothing else is allowed.
4. **Verify** deterministically: every quote must appear verbatim on the cited page, or in
   the cited transcript segment with that segment's timestamp; every SQL claim must re-run
   read-only and return rows.
5. **Self-audit** (LLM): grade the draft against the evidence. On failure, save a reusable
   lesson to ``agent_lessons.json`` and retry once with ``BOTH``.

Without ``GOOGLE_API_KEY`` the agent runs in *evidence mode*: deterministic routing and SQL
templates, and an answer made only of verbatim evidence (no generated prose).
"""

from __future__ import annotations

import datetime as dt
import difflib
import functools
import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from boc_config import get_settings
from boc_db import (SCHEMA_FOR_PROMPT, TOWNSHIP_RECORD, ReadOnlyViolation, citation_provenance, get_page_text,
                    run_readonly_select, sql_provenance)
from boc_members import ALL_KEYS
from boc_models import (AgentResponse, AuditResult, Chunk, Citation, Claim, DraftAnswer, Route)
from boc_pdf import normalize_for_match
from boc_rag import hybrid_search

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lessons (self-improvement memory)
# ---------------------------------------------------------------------------


def load_lessons(path: Path | None = None) -> list[dict[str, Any]]:
    path = Path(path or get_settings().lessons_path)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        log.warning("agent_lessons.json is not valid JSON; ignoring it")
        return []


def save_lesson(lesson: str, question: str, path: Path | None = None) -> bool:
    """Append a concise reusable rule; near-duplicates only bump a counter. Returns True if new."""
    lesson = re.sub(r"\s+", " ", lesson).strip()
    if not lesson:
        return False
    path = Path(path or get_settings().lessons_path)
    lessons = load_lessons(path)
    for item in lessons:
        if difflib.SequenceMatcher(None, item["lesson"].lower(), lesson.lower()).ratio() > 0.85:
            item["count"] = item.get("count", 1) + 1
            item["last_seen"] = dt.datetime.now().isoformat(timespec="seconds")
            path.write_text(json.dumps(lessons, indent=2))
            return False
    lessons.append({"lesson": lesson, "count": 1, "source_question": question[:200],
                    "created": dt.datetime.now().isoformat(timespec="seconds")})
    path.write_text(json.dumps(lessons, indent=2))
    return True


def lessons_text(limit: int | None = None) -> str:
    n = get_settings().lessons_limit if limit is None else limit
    items = sorted(load_lessons(), key=lambda x: -x.get("count", 1))
    items = items[:n] if n else items
    return "\n".join(f"- {i['lesson']}" for i in items) or "- (none yet)"


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

_VOTE_WORDS = re.compile(r"\b(vote[sd]?|voting|aye|ayes|nay|nays|no votes?|abstain\w*|absent|recus\w*|tally|tallies|"
                         r"how many|count|unanimous\w*|roll[- ]call|dissent\w*|opposed)\b", re.I)
_DOC_WORDS = re.compile(r"\b(why|what (?:does|did|is)|say|says|said|text|discuss\w*|reason|purpose|amend\w*|"
                        r"contract|award\w*|law|statute|n\.?j\.?s\.?a|section|chapter|summar\w*|explain|describe|"
                        r"public comment|hearing|introduc\w*|adopt\w*|when was)\b", re.I)


class RouteDecision(BaseModel):
    route: Route
    reason: str = ""


_MEMBER_WORDS = re.compile(r"\b(mayor|director|department|served|serv(?:e|es|ing)|terms?|joined|left the board|resign\w*|"
                           r"elected|sworn|history|biograph\w*|background|who (?:is|was|were) (?:on|the))\b", re.I)


# Money questions: answered from the payments ledger (bill lists), with the documents for context.
_MONEY_WORDS = re.compile(r"\b(paid|pay(?:s|ing)?|payments?|bill\s*lists?|bills|vendors?|payees?|invoices?|spent|"
                          r"spend\w*|how\s+much|purchase\s+orders?|p\.?o\.?\s*(?:no\.?|number|#)|payroll)\b", re.I)
_PO_IN_Q = re.compile(r"\b(\d{2}-\d{5})\b")
# Campaign finance: answered from an outside record the user supplied (boc_campaign.py), never from Township files.
_AUDIT_WORDS = re.compile(r"\baudit|\bauditors?\b|recommendations?\b|corrective\s+action|\bfindings?\b", re.I)
_LEVY_WORDS = re.compile(r"\blevy\b|raised\s+by\s+tax|amount\s+to\s+be\s+raised|municipal\s+purposes|"
                         r"(?:municipal|township|adopted|introduced)\s+budget|property\s+tax|tax\s+bill|"
                         r"(?:school|county)\s+tax",
                         re.I)
_OFFICIAL_WORDS = re.compile(r"officials?(?:\s+in\s+office)?|\bmayor\b|chief\s+financial\s+officer|\bCFO\b|"
                             r"township\s+(?:clerk|attorney|administrator)|tax\s+(?:collector|assessor)|magistrate|"
                             r"municipal\s+judge|\bjudge\b|police\s+chief|fire\s+chief|health\s+officer|"
                             r"court\s+administrator", re.I)
_CAMPAIGN_WORDS = re.compile(r"\bcampaign|\bELEC\b|contribut|\bdonors?\b|\bdonations?\b|fund-?rais|\braised?\b|"
                             r"war\s*chest|election\s+(?:spending|expenses|finance)|\bexpenditures?\b", re.I)
# Financial disclosure statements (Local Government Ethics Law): an outside record the user downloaded from DCA's FDS
# search (boc_disclosures.py). Other filers are named with the Township position that made them file.
_DISCLOSURE_WORDS = re.compile(r"\bdisclos|\bFDS\b|ethics\s+(?:law|form|filing)|sources?\s+of\s+income|income\s+sources?|"
                               r"business\s+interests?|\bemploy(?:er|ed|ment)\b|outside\s+(?:job|income|work)|"
                               r"\b(?:own|owns|owned)\s+(?:a\s+)?(?:business|company|firm|property|properties)|"
                               r"\bday\s+job\b|\boccupation\b|\bwork\s+for\b", re.I)
# The Planning Board, where the Mayor (Class I) and a commissioner (Class III) sit (boc_planning.py).
_PLANNING_WORDS = re.compile(r"planning\s+board|\bclass\s+(?:i{1,3}|iv|[1-4])\b|\bmayor'?s\s+designee|site\s+plans?\b|"
                             r"\bsubdivisions?\b|\bvariances?\b|area\s+in\s+need|in\s+need\s+of\s+redevelopment|"
                             r"redevelopment\s+(?:investigation|study|area|plan)|master\s+plan|consisten\w+\s+with", re.I)
# The Township's other boards (boc_boards.py): the zoning board, historic preservation, rent leveling, shade tree and
# library boards' calendars and posted records, and the sentences in them naming the Board or one of its members.
_BOARDS_WORDS = re.compile(r"zoning\s+board|board\s+of\s+adjustment|\bZBA\b|historic\s+preservation|\bHPC\b|"
                           r"\blandmarks?\b|rent\s+level(?:l?ing)?|rent\s+control|shade\s+tree|library\s+(?:board|"
                           r"trustees?)|other\s+boards?|\bboards\s+and\s+commissions\b", re.I)
# The Township's Public Notices pages (boc_site.py): contract awards, change orders, Sunshine and bid notices.
_NOTICE_WORDS = re.compile(r"public\s+notices?|notices?\s+of\s+(?:award|contract|adoption|pending)|contracts?\s+"
                           r"(?:award\w*|extended)|award(?:ed)?\s+(?:of\s+)?contracts?|change\s+orders?|sunshine\s+"
                           r"notice|legal\s+(?:ad|notice)|\bRF[PQ]s?\b|request\s+for\s+(?:proposals|qualifications)|"
                           r"bid\s+(?:notice|tally|results?|advertisement)|affidavits?\s+of\s+publication|"
                           r"meeting\s+schedule|annual\s+notice|\badvertis(?:ed?|ing|es)\b|\bnotices?\s+(?:say|state|print|show)s?\b", re.I)
# What a contract came to cost, and who else wanted it: change orders, the budgets' yearly lists of the ones over 20
# percent, bids that were rejected or drew one bidder (boc_contracts.py).
# who sells to whom, and who owns the businesses ('Who owns 777 Nutley LLC?', 'What did the Township buy from Ciccolini?')
_BUSINESS_WORDS = re.compile(r"(?i)\b(?:owns?|owned|owners?|ownership|(?:who|people|person|investors?)\s+(?:is|are|was|were)?\s*behind|"
                             r"sells?|sold|selling|sellers?|buys?|bought|buying|buyers?|deeds?|landlords?|leas(?:e|es|ed|ing)|vendors?|"
                             r"suppliers?|compan(?:y|ies)|business(?:es)?|LLC|liquor|investors?)\b")
_PROPERTY_WORDS = re.compile(r"(?i)\b(?:propert(?:y|ies)|land|buildings?|lots?|real\s+estate|deeds?|leas(?:e|es|ed)|acqui\w+|vehicles?|surplus)\b")
_LICENCE_WORDS = re.compile(r"(?i)\bliquor|\b(?:consumption|pocket)\s+licen[cs]e")
_CHANGE_ORDER_WORDS = re.compile(
    r"\bchange\s+orders?\b|\b(?:20|twenty)\s*(?:%|per\s?cent)|"
    r"\bcontracts?\b[^?]{0,70}\b(?:rais(?:ed?|ing)|increas\w*|exceed\w*|overr[ua]n\w*|grew|grow\w*|went\s+(?:up|over))\b|"
    r"\b(?:rais(?:ed?|ing)|increas\w*|exceed\w*|overr[ua]n\w*)\b[^?]{0,70}\bcontracts?\b", re.I)
_BID_WORDS = re.compile(r"\b(?:bids?|bidders?|bidding|rebid\w*|proposals?)\b", re.I)
# Conflicts of interest: the Local Finance Board's published advisory opinions (boc_rules.py), by the Board's own topics.
_CONFLICT_WORDS = re.compile(
    r"conflicts?\s+of\s+interest|\bethic\w*|\brecus\w*|\badvisory\s+opinions?|\blocal\s+finance\s+board\b|"
    r"\b(?:his|her|their|own|a|commissioner'?s|member'?s|mayor'?s|official'?s)\s+(?:own\s+)?(?:brother|sister|son|daughter|"
    r"wife|husband|spouse|child(?:ren)?|cousin|relatives?|famil(?:y|ies)|business|company|firm)\b", re.I)
_OPINION_TOPICS = (
    (re.compile(r"(?i)\b(?:brother|sister|son|daughter|wife|husband|spouse|child|children|cousin|relatives?|famil(?:y|ies|ial)|"
                r"kin|parents?|mother|father)\b"), "FAMILIAL RELATIONSHIPS"),
    (re.compile(r"(?i)\b(?:bids?|contracts?|sells?|vendors?|business|company|firm|owns?|property|purchas\w*|buy\w*)\b"),
     "SELF-INTEREST/PURCHASES/CONTRACTS"),
    (re.compile(r"(?i)\b(?:lawsuits?|suing|sued|clients?|redevelopment|propert(?:y|ies)|plan)\b"), "LEGAL OR BUSINESS CONFLICTS"),
    (re.compile(r"(?i)\b(?:jobs?|employ\w*|positions?|offices?|works?|serves?|fire(?:fighter|man)?|police)\b"),
     "INCOMPATIBILITY OF OFFICE/OUTSIDE EMPLOYMENT"))
# Service long before the online records: the Township website's roster and list of mayors since 1912.
_ROSTER_WORDS = re.compile(r"since\s+19\d\d|19[1-9]\d|200[0-7]|\bformer\s+(?:mayor|commissioner)s?|\broster\b|"
                           r"\bpast\s+(?:mayor|commissioner)s?|\bfirst\s+(?:mayor|commissioner|elected)|"
                           r"how\s+long|\bwho\s+(?:has\s+)?(?:served|was\s+mayor)|\blist\s+of\s+(?:mayors|commissioners)",
                           re.I)
# Commissioner elections: the Essex County Clerk's results (boc_elections.py), an outside record.
_ELECTION_WORDS = re.compile(r"\belect(?:ion|ions|ed)\b|re-?elect|\bcandidates?\b|\bballots?\b|\bran\s+(?:for|again)\b|"
                             r"\b(?:won|lost|win|lose)\b|\bvoters?\b|\bturnout\b|\bvote\s+(?:count|totals?|share)\b|"
                             r"votes\s+did\b.{0,40}\b(?:get|receive)|\b(?:got|received)\b.{0,20}\bvotes\b", re.I)
# First words that do not identify a vendor ('TOWNSHIP OF BLOOMFIELD', 'COUNTY OF ESSEX', 'US BANK ...').
_GENERIC_VENDOR_WORDS = frozenset(
    "TOWNSHIP COUNTY STATE TREASURER TREAS NEW JERSEY NORTH SOUTH EAST WEST THE BANK AMERICAN NATIONAL FIRST CITY "
    "ESSEX NUTLEY INC LLC CORP COMPANY ASSOCIATES ASSOC SERVICES SERVICE GROUP PAYROLL AGENCY ACCOUNT SUPPLY SUPPLIES "
    "MUNICIPAL PUBLIC DEPT DEPARTMENT OFFICE HOME MAJOR LEAGUE GENERAL UNITED STATES SCHOOL MONEY PETTY CASH CUSTODIAN "
    "FUND TRUST HEALTH POLICE FIRE WATER SEWER COMM COMMISSION AUTHORITY UTILITY ENERGY ELECTRIC EQUIPMENT "
    "BILL BILLS LIST LISTS ITEM ITEMS PAYMENT PAYMENTS PAID WHICH WHAT MUCH".split())   # words questions use


@functools.lru_cache(maxsize=1)
def _vendors() -> tuple[tuple[str, tuple[str, ...]], ...]:
    try:
        rows = run_readonly_select("SELECT vendor_key, MIN(vendor) AS vendor FROM payments GROUP BY vendor_key",
                                   max_rows=1_000_000)   # every payee, not the answer-sized default
    except Exception:  # no payments table yet
        return ()
    out = []
    for r in rows:
        toks = tuple(t for t in re.findall(r"[A-Z0-9]+", r["vendor"].upper())
                     if len(t) >= 4 and t not in _GENERIC_VENDOR_WORDS)
        out.append((r["vendor_key"], toks))
    return tuple(out)


def vendor_keys_in(question: str) -> list[str]:
    """Vendors a question names: the whole name ('777 Nutley LLC' -> 777NUTLEYLLC), else the first distinctive
    word of the vendor's name ('Inglesino' -> INGLESINO TAYLOR, INGLESINO,WEBSTER,WYCISKALA)."""
    qkey = re.sub(r"[^A-Z0-9]", "", question.upper())
    words = set(re.findall(r"[A-Z0-9]+", question.upper()))
    cap = get_settings().name_match_limit
    whole = [k for k, _ in _vendors() if len(k) >= 6 and k in qkey]
    if whole:
        return whole[:cap] if cap else whole
    first = [k for k, toks in _vendors() if toks and toks[0] in words]
    return first[:cap] if cap else first


@functools.lru_cache(maxsize=1)
def _givers() -> tuple[tuple[str, str, int], ...]:
    """(key, name, is_individual) for every contributor and listed employer in the itemized ELEC data."""
    try:
        rows = run_readonly_select(
            "SELECT contributor_key AS k, MIN(contributor) AS n, MAX(is_individual) AS i FROM campaign_contributions "
            "WHERE contributor_key <> '' GROUP BY contributor_key UNION SELECT employer_key, MIN(employer), 0 "
            "FROM campaign_contributions WHERE employer_key <> '' GROUP BY employer_key", max_rows=1_000_000)
    except Exception:  # no contributions imported
        return ()
    return tuple((r["k"], r["n"], r["i"]) for r in rows)


_GIVER_SKIP = {"NUTLEY", "TOWNSHIP", "COUNTY", "ESSEX", "COMMISSIONER", "COMMISSIONERS", "CAMPAIGN", "CAMPAIGNS",
               "CONTRIBUTION", "CONTRIBUTIONS", "CONTRIBUTE", "CONTRIBUTED", "CONTRIBUTOR", "CONTRIBUTORS", "DONATED",
               "DONORS", "DONATIONS", "GIVERS", "VENDOR", "VENDORS", "PAYEE", "PAYEES", "MONEY", "GIVEN", "ELECTION",
               "MAYOR", "BOARD", "WHICH", "WHAT", "THEIR", "THERE", "ABOUT"}


def giver_keys_in(question: str) -> list[str]:
    """Contributors or employers a question names: the whole name ('Thomas Greco Publishing'), else a distinctive
    word of an organisation's name ('Greco' -> THOMAS GRECO PUBLISHING INC). People are matched only by full name."""
    qkey = re.sub(r"[^A-Z0-9]", "", question.upper())
    cap = get_settings().name_match_limit
    whole = [k for k, _, _ in _givers() if len(k) >= 8 and k in qkey]
    if whole:
        return whole[:cap] if cap else whole
    words = {w for w in re.findall(r"[A-Z]{5,}", question.upper()) if w not in _GIVER_SKIP} - set(_known_commissioners())
    hits = [k for k, n, ind in _givers() if not ind and words & set(re.findall(r"[A-Z]{5,}", n.upper()))]
    return hits[:cap] if cap else hits


def contribution_sql(q: str, names: list[str]) -> list[tuple[str, tuple]]:
    """Itemized ELEC contributions (an outside record): per member, per named giver, and giver/payee name matches."""
    out: list[tuple[str, tuple]] = []
    prov = ("'ELEC itemized contributions supplied by the user (outside record, not a Township document)' "
            "AS provenance")
    if names:
        ph = ",".join("?" * len(names))
        out.append((f"SELECT member_key, election_year, COUNT(*) AS contributions, ROUND(SUM(amount),2) AS total, {prov} "
                    f"FROM campaign_contributions WHERE member_key IN ({ph}) GROUP BY member_key, election_year "
                    "ORDER BY member_key, election_year DESC", tuple(n.upper() for n in names)))
        out.append((f"SELECT member_key, contributor, contributor_type, employer, COUNT(*) AS contributions, "
                    "ROUND(SUM(amount),2) AS total, MIN(contribution_date) AS first, MAX(contribution_date) AS last, "
                    f"source_file, GROUP_CONCAT(row_number) AS sheet_rows FROM campaign_contributions "
                    f"WHERE member_key IN ({ph}) GROUP BY member_key, contributor_key ORDER BY total DESC",
                    tuple(n.upper() for n in names)))
    keys = giver_keys_in(q)
    if keys:
        ph = ",".join("?" * len(keys))
        out.append((f"SELECT contribution_date, contributor, employer, occupation, contributor_type, amount, recipient, "
                    f"election_year, source_file, row_number AS sheet_row, {prov} FROM campaign_contributions "
                    f"WHERE contributor_key IN ({ph}) OR employer_key IN ({ph}) ORDER BY contribution_date",
                    (*keys, *keys)))
    if re.search(r"vendor|payee|paid|payments?|contracts?|contractor|bill", q, re.I):
        who = " AND member_key IN (%s)" % ",".join("?" * len(names)) if names else ""
        out.append(("SELECT match_basis, individual, contributor_names, member_key, contributions, contributed, first_contribution, "
                    "last_contribution, payee_names, payments, paid, first_payment, last_payment, resolutions, "
                    "source_file, contribution_rows, 'matched on the name; individual=1 is a person' "
                    f"AS match_note FROM campaign_vendor_matches WHERE 1 = 1{who} ORDER BY paid DESC",
                    tuple(n.upper() for n in names)))
    return out


def election_sql(q: str, names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """Commissioner election results (an outside record from the Essex County Clerk): every candidate's line for the
    elections asked about (all of them when no year is named), and the named members' results across elections."""
    prov = ("'Essex County Clerk election results (outside record, not a Township document); seated_after is from "
            "the Board''s own records' AS provenance")
    out: list[tuple[str, tuple]] = []
    yf = (" WHERE substr(r.election_date,1,4) IN (%s)" % ",".join("?" * len(years))) if years else ""
    out.append((f"SELECT r.election_date, c.election, r.place, r.candidate, r.votes, r.percent, r.member_key, "
                f"r.seated_after, r.quote, c.reporting, c.total, c.status, c.source_url, c.last_updated, {prov} "
                f"FROM election_results r JOIN election_contests c USING (election_date, contest){yf} "
                "ORDER BY r.election_date, r.place", tuple(years)))
    if names:
        ph = ",".join("?" * len(names))
        out.append((f"SELECT r.member_key, r.election_date, r.place, r.votes, r.percent, r.seated_after, c.status, "
                    f"c.source_url, {prov} FROM election_results r JOIN election_contests c USING (election_date, "
                    f"contest) WHERE r.member_key IN ({ph}) ORDER BY r.member_key, r.election_date",
                    tuple(n.upper() for n in names)))
    return out


def planning_sql(q: str, names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """The Planning Board's own records: the named members' attendance and recorded votes there (all of them when
    none is named), their votes other than yes, the Board's referrals of redevelopment investigations, and the
    Planning Board items whose heading or motion uses a distinctive word of the question ('777', 'Franklin')."""
    prov = ("'Planning Board minutes (the Mayor and one commissioner sit on the Planning Board, N.J.S.A. 40:55D-23); "
            "not a Board of Commissioners vote' AS provenance")
    w, params = ["1 = 1"], []
    if names:
        w.append("member_key IN (%s)" % ",".join("?" * len(names)))
        params += [n.upper() for n in names]
    if years:
        w.append("substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years)))
        params += years
    where = " AND ".join(w)
    cols = ("meeting_date, member_key, seat, kind, answer, note, subject, substr(motion, 1, 300) AS motion, "
            f"block_tally AS all_members_answers, designee_also_voted, source_file, page_number, {prov}")
    out = [(f"SELECT member_key, seat, substr(meeting_date, 1, 4) AS year, SUM(kind = 'attendance' AND answer = "
            f"'PRESENT') AS present, SUM(kind = 'attendance' AND answer <> 'PRESENT') AS excused_or_absent, "
            f"SUM(kind = 'vote' AND answer = 'YES') AS voted_yes, SUM(kind = 'vote' AND answer = 'NO') AS voted_no, "
            f"SUM(kind = 'vote' AND answer = 'ABSTAIN') AS abstained, {prov} FROM pb_member_records WHERE {where} "
            "GROUP BY 1, 2, 3 ORDER BY 3, 1", tuple(params)),
           (f"SELECT {cols} FROM pb_member_records WHERE {where} AND kind = 'vote' AND (answer <> 'YES' OR "
            "designee_also_voted = 1) ORDER BY meeting_date", tuple(params))]
    terms = [t for t in re.findall(r"\b(\d{2,4}(?:-\d{1,4})?|[A-Z][a-z]{3,})\b", q)
             if t.lower() not in {"planning", "board", "mayor", "commissioner", "class", "which", "what", "when",
                                  "where", "there", "their", "nutley", "township", "vote", "votes", "voted", "does",
                                  "have", "were", "with", "avenue", "street", "place", "road", "lane", "drive",
                                  "boulevard", "terrace", "meeting", "meetings"} and not re.fullmatch(r"(?:19|20)\d\d", t)
             and t.upper() not in {n.upper() for n in names}]
    for t in terms:
        out.append((f"SELECT {cols} FROM pb_member_records WHERE kind = 'vote' AND (subject LIKE ? OR motion LIKE ?) "
                    "ORDER BY meeting_date", (f"%{t}%", f"%{t}%")))
    if not terms:
        out.append((f"SELECT {cols} FROM pb_member_records WHERE {where} AND kind = 'vote' ORDER BY meeting_date "
                    "DESC", tuple(params)))
    out.append(("SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items WHERE "
                "description LIKE '%Planning Board%' AND (description LIKE '%investigation%' OR description LIKE "
                "'%refer%') ORDER BY meeting_date", ()))
    out.append(("SELECT meeting_date, title, cancelled, doc_count FROM pb_meetings" +
                (" WHERE substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years)) if years else "") +
                " ORDER BY meeting_date", tuple(years)))
    return out


def roster_sql(names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """The Township website's roster of commissioners and list of mayors since 1912, years exactly as printed:
    the named members' rows (matched by full name when stored), or everyone serving in the years asked."""
    prov = ("'the Township website''s own published list (' || source_file || '), not a Board record; years as "
            "printed' AS provenance")
    cols = f"list, name, years, first_year, last_year, open_ended, member_key, source_file, {prov}"
    if names:
        return [(f"SELECT {cols} FROM township_roster WHERE member_key IN (%s) ORDER BY list, position"
                 % ",".join("?" * len(names)), tuple(n.upper() for n in names))]
    if years:
        lo, hi = int(min(years)), int(max(years))
        return [(f"SELECT {cols} FROM township_roster WHERE first_year <= ? AND (last_year >= ? OR open_ended = 1) "
                 "ORDER BY list, first_year", (hi, lo))]
    return [(f"SELECT {cols} FROM township_roster ORDER BY list, position", ())]


# capitalised words of a question about notices that are not a firm's name
_NOTICE_PLAIN = re.compile(r"(?i)clerk\w*|legal|public|notices?|contracts?|awards?|awarded|change|orders?|ordinances?|resolutions?|"
                           r"adopt\w*|introduc\w*|posted|advertis\w*|show|list|give|tell|since|after|between|during|special|regular|"
                           r"commissioners|website|newspaper|essex|jersey|sun")
_CONTRACT_NOTICE_COLS = ("measure_id, meeting_date, kind, process, awarded_to, work, term, amount_words, amount, original_measure, "
                         "order_no, posted_in, posted_on, note, source_file, page_number")


def notices_sql(q: str, years: list[str]) -> list[tuple[str, tuple]]:
    """The Clerk's legal notices: the contracts and change orders advertised (of the firm or the years a question
    names), the ordinances advertised as adopted or introduced, and the other files on the Public Notices pages
    (Sunshine notices, bid notices), listed by title; their text comes through document search."""
    prov = "'a notice the Township posted on its Public Notices page' AS provenance"
    yf = (" AND (" + " OR ".join(["title LIKE ?"] * len(years)) + ")") if years else ""
    df = " AND substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years)) if years else ""
    out: list[tuple[str, tuple]] = []
    firms = [w for w in re.findall(r"\b[A-Z][A-Za-z'&]{3,}\b", q) if w.lower() not in _COMMON_CAPS
             and w.upper() not in ALL_KEYS and w.lower() not in _MONTHS and not _NOTICE_PLAIN.fullmatch(w)]
    if firms:
        out.append((f"SELECT {_CONTRACT_NOTICE_COLS} FROM contract_notices WHERE ("
                    + " OR ".join(["awarded_to LIKE ?"] * len(firms)) + f"){df} ORDER BY meeting_date",
                    (*(f"%{w}%" for w in firms), *years)))
    elif re.search(r"(?i)contract|change\s+order|award|extension|extended|agreement", q):
        out.append((f"SELECT {_CONTRACT_NOTICE_COLS} FROM contract_notices WHERE 1 = 1{df} ORDER BY meeting_date DESC, "
                    "source_file, page_number", tuple(years)))
    if re.search(r"(?i)ordinance|adopt|introduc", q):
        out.append(("SELECT ord_no, step, meeting_date, hearing_date, substr(title, 1, 160) AS title, votes AS roll_call_printed, "
                    f"posted_in, posted_on, note, source_file, page_number FROM ordinance_notices WHERE bound = 0{df} "
                    "ORDER BY meeting_date DESC, ord_no", tuple(years)))
    out.append((f"SELECT title, source_file, page_count, {prov} FROM processed_files WHERE document_type = "
                f"'public_notice'{yf} ORDER BY title", tuple(f"%{y}%" for y in years)))
    return out


def boards_sql(q: str, names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """The Township's other boards (zoning, historic preservation, rent leveling, shade tree, library): their meetings
    by year, the sentences in their records that name the Board of Commissioners or one of its members by title
    (the named members' only, when the question names some), and their posted files for the years asked."""
    prov = ("'records of ' || board || ', not the Board of Commissioners (no member of the zoning board may hold an "
            "elective office, N.J.S.A. 40:55D-69)' AS provenance")
    yf = (" AND substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years))) if years else ""
    out = [("SELECT board, substr(meeting_date, 1, 4) AS year, COUNT(*) AS meetings_listed, SUM(cancelled) AS "
            f"cancelled, SUM(doc_count) AS files_listed, {prov} FROM board_meetings WHERE 1 = 1{yf} GROUP BY 1, 2 "
            "ORDER BY 1, 2", tuple(years))]
    # the named members' mentions; with no member named, every mention of a member or of the Board itself
    which = ("kind = 'member' AND member_key IN (%s)" % ",".join("?" * len(names))) if names else "1 = 1"
    out.append((f"SELECT meeting_date, board, kind, member_key, title_used, quote, source_file, page_number, {prov} "
                f"FROM board_mentions WHERE {which}{yf} ORDER BY meeting_date",
                tuple(n.upper() for n in names) + tuple(years)))
    out.append(("SELECT meeting_date, title, source_file, page_count, 'a file the board posted (not a Board of "
                "Commissioners record)' AS provenance FROM processed_files WHERE document_type = 'other_board'"
                + yf + " ORDER BY meeting_date DESC", tuple(years)))
    return out


def disclosure_sql(q: str, names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """Financial Disclosure Statements (an outside record): what the named commissioners reported, section by
    section, and the positions they listed; with no commissioner named, who filed which years. Other filers appear
    by name with the positions and the business interests and income sources they listed."""
    prov = ("'Financial Disclosure Statement downloaded by the user from the DCA FDS search (outside record, not a "
            "Township document)' AS provenance")
    yf = (" AND s.year_of_service IN (%s)" % ",".join("?" * len(years))) if years else ""
    out: list[tuple[str, tuple]] = []
    if names:
        ph = ",".join("?" * len(names))
        params = (*[n.upper() for n in names], *[int(y) for y in years])
        out.append((f"SELECT s.member_key, s.year_of_service, s.fds_id, i.section, i.whose, i.name, "
                    f"CASE WHEN i.whose IN ('Spouse', 'Joint') THEN s.spouse_name ELSE '' END AS spouse_name, i.pct_own, "
                    f"i.none_reported, s.file_name, i.page_number, {prov} FROM disclosure_items i JOIN "
                    f"disclosure_statements s USING (fds_id) WHERE s.member_key IN ({ph}){yf} "
                    "ORDER BY s.member_key, s.year_of_service DESC, i.section, i.line_no", params))
        out.append((f"SELECT s.member_key, s.year_of_service, s.fds_id, s.filed_on, s.certified_on, p.agency, p.position, "
                    f"s.file_name, s.page_start, {prov} FROM disclosure_positions p JOIN disclosure_statements s "
                    f"USING (fds_id) WHERE s.member_key IN ({ph}){yf} ORDER BY s.member_key, s.year_of_service DESC, "
                    "p.line_no", params))
    else:
        out.append((f"SELECT s.member_key, s.year_of_service, s.fds_id, s.filed_on, s.file_name, s.page_start, {prov} "
                    "FROM disclosure_statements s WHERE s.member_key IS NOT NULL" + yf +
                    " ORDER BY s.member_key, s.year_of_service", tuple(int(y) for y in years)))
        out.append(("SELECT s.filer, s.year_of_service, s.fds_id, (SELECT GROUP_CONCAT(DISTINCT p.agency || ': ' || "
                    "p.position) FROM disclosure_positions p WHERE p.fds_id = s.fds_id) AS positions_listed, "
                    "(SELECT GROUP_CONCAT(i.section || ' ' || i.whose || ': ' || i.name, '; ') FROM disclosure_items i "
                    "WHERE i.fds_id = s.fds_id AND i.none_reported = 0 AND i.section IN ('A', 'D')) AS income_and_business, "
                    f"s.file_name, s.page_start, {prov} FROM disclosure_statements s WHERE s.member_key IS NULL" + yf +
                    " ORDER BY s.year_of_service DESC, s.filer", tuple(int(y) for y in years)))
    return out


def payment_sql(q: str, years: list[str]) -> list[tuple[str, tuple]]:
    out: list[tuple[str, tuple]] = []
    yf = (" AND substr(p.meeting_date,1,4) IN (%s)" % ",".join("?" * len(years))) if years else ""
    keys = vendor_keys_in(q)
    if keys:
        ph = ",".join("?" * len(keys))
        out.append(("SELECT p.vendor_key, MIN(p.vendor) AS vendor, COUNT(*) AS payments, ROUND(SUM(p.amount),2) AS total, "
                    "MIN(p.meeting_date) AS first_list, MAX(p.meeting_date) AS last_list, "
                    "SUM(b.status <> 'reconciled') AS lines_on_unreconciled_lists "
                    f"FROM payments p JOIN bill_lists b USING (source_file) WHERE p.vendor_key IN ({ph}){yf} "
                    "GROUP BY p.vendor_key ORDER BY total DESC", (*keys, *years)))
        out.append(("SELECT p.meeting_date, p.po_number, p.vendor, p.amount, b.status AS list_status, p.source_file, "
                    "p.page_number, p.raw_line FROM payments p JOIN bill_lists b USING (source_file) "
                    f"WHERE p.vendor_key IN ({ph}){yf} ORDER BY p.meeting_date, p.page_number", (*keys, *years)))
    for po in _PO_IN_Q.findall(q):
        out.append(("SELECT p.meeting_date, p.po_number, p.vendor, p.amount, b.status AS list_status, p.source_file, "
                    "p.page_number, p.raw_line FROM payments p JOIN bill_lists b USING (source_file) "
                    "WHERE p.po_number = ? ORDER BY p.meeting_date", (po,)))
    if not keys and re.search(r"\b(top|largest|biggest|most|highest)\b", q, re.I):
        out.append(("SELECT p.vendor_key, MIN(p.vendor) AS vendor, COUNT(*) AS payments, ROUND(SUM(p.amount),2) AS total "
                    f"FROM payments p WHERE 1=1{yf} GROUP BY p.vendor_key ORDER BY total DESC", tuple(years)))
    days = _dates_in(q)
    if days and re.search(r"\bbill|payroll", q, re.I):
        out.append(("SELECT meeting_date, list_date, line_count, parsed_total, stated_total, status, regular_payroll, "
                    "overtime_payroll, total_payroll, grand_total, source_file FROM bill_lists WHERE meeting_date IN (%s)"
                    % ",".join("?" * len(days)), tuple(days)))
    return out


# words of a question that begin with a capital but name no business
_BUSINESS_PLAIN = re.compile(r"(?i)llc|l\.?l\.?c\.?|inc|corp|company|the|a|an|and|of|in|on|at|for|to|by|from|board|boc|commissioners?|mayor|"
                             r"township|town|nutley|jersey|new|essex|county|avenue|ave|street|road|clerk|ordinance|resolution|liquor|"
                             r"license|licence|llcs?|list|show|tell|name|give|many|much|any|all|have|has|had|been|property|properties")


def business_terms(q: str) -> list[str]:
    """The names in a question that could be a business, an owner or an address: runs of capitalised words and house
    numbers without the ordinary words around them ('Who owns 777 Nutley, LLC ...' -> '777 Nutley'; 'Did Diamond
    Spring ...' -> 'Diamond Spring')."""
    out: list[str] = []
    for run in re.findall(r"(?:\b\d{2,5}\s+)?\b[A-Z][\w&'.-]*(?:\s+(?:&\s+)?[A-Z][\w&'.-]*)*", q):
        words = [w.strip(".,'") for w in run.split()]
        def plain(w: str) -> bool:
            return bool(_BUSINESS_PLAIN.fullmatch(w)) or w.lower() in _COMMON_CAPS or w.lower() in _MONTHS
        while words and plain(words[0]):
            words.pop(0)
        number = bool(words) and words[0].isdigit()       # '777 Nutley' and '800 Bloomfield Avenue' keep the next word
        while len(words) > (2 if number else 0) and plain(words[-1]):
            words.pop()
        words = [w for w in words if w]
        if words and not (len(words) == 1 and (words[0].isdigit() or len(words[0]) < 3)) and not (
                len(words) == 1 and words[0].upper() in ALL_KEYS):
            out.append(" ".join(words))
    return list(dict.fromkeys(out))


_OUTSIDE_SALE = ("CASE source_kind WHEN 'county_register' THEN 'a deed in the Essex County Register (outside record)' WHEN "
                 "'state_sales_file' THEN 'the State''s list of deeds, SR-1A (outside record)' WHEN 'company_statement' THEN "
                 "'the company''s own website (outside record)' WHEN 'press' THEN 'a news article (outside record)' WHEN 'trade_directory' THEN 'a trade directory (outside record)' "
                 "WHEN 'other_government' THEN 'another public body''s website (outside record)' ELSE "
                 "'a Township document' END AS provenance")


def business_sql(q: str, years: list[str]) -> list[tuple[str, tuple]]:
    """Who sold what to whom and who owns the businesses (boc_business.py): the rows for the companies, people or
    addresses a question names; with none named, the property sales, the licence transfers or the largest sellers."""
    deal = ("deal, event_date, kind, seller, seller_signed_by, buyer, property, price, measures, note, source, page_number, "
            + _OUTSIDE_SALE)
    own = "business, name, role, percent, as_of, note, source, url, page_number, deal, " + _OUTSIDE_SALE
    lic = ("meeting_date, measure_id, seller, seller_trade_name, buyer, buyer_trade_name, premises, effective, note, source_file, "
           "page_number")
    tot = "vendor, kind, sells, payments, paid, first_payment, last_payment, measure_id, source_file, page_number, note"
    out: list[tuple[str, tuple]] = []

    def like(columns: str, term: str) -> tuple[str, tuple]:
        cols = columns.split()
        return "(" + " OR ".join(f"{c} LIKE ?" for c in cols) + ")", (f"%{term}%",) * len(cols)
    for t in business_terms(q):
        w, p = like("e.legal_name p.person_or_parent_entity_name", t)
        out.append(("SELECT e.legal_name, p.person_or_parent_entity_name, p.role, p.ownership_pct, p.effective_date, p.verbatim_quote, "
                    "p.source_file, p.page_number, CASE p.document_type WHEN 'township_record' THEN 'official Township record' ELSE "
                    "'outside record' END AS provenance FROM business_principals p JOIN business_entities e USING (entity_id) WHERE "
                    f"{w} ORDER BY p.role LIKE 'owner%' DESC, p.effective_date DESC", p))
        w, p = like("business name note", t)
        out.append((f"SELECT {own} FROM business_owners WHERE {w} OR deal IN (SELECT deal FROM business_owners WHERE deal <> '' "
                    f"AND {w}) ORDER BY {w} DESC, rowid", p * 3))
        w, p = like("deal seller seller_signed_by buyer property", t)
        out.append((f"SELECT {deal} FROM property_deals WHERE {w} ORDER BY event_date", p))
        w, p = like("vendor note", t)
        out.append((f"SELECT {tot} FROM vendor_totals WHERE {w} ORDER BY paid DESC", p))
        w, p = like("seller seller_trade_name buyer buyer_trade_name premises", t)
        out.append((f"SELECT {lic} FROM licence_transfers WHERE {w} ORDER BY meeting_date", p))
        w, p = like("deal quote", t)
        out.append(("SELECT deal, said_on, speaker, about, quote, source_file, page_number FROM deal_quotes WHERE deal IN (SELECT "
                    f"deal FROM deal_quotes WHERE {w}) ORDER BY said_on", p))
    if out:
        return out
    if _LICENCE_WORDS.search(q):
        yf = " WHERE substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years)) if years else ""
        return [(f"SELECT {lic} FROM licence_transfers{yf} ORDER BY meeting_date", tuple(years))]
    if _PROPERTY_WORDS.search(q):
        yf = " WHERE substr(event_date, 1, 4) IN (%s)" % ",".join("?" * len(years)) if years else ""
        return [(f"SELECT {deal} FROM property_deals{yf} ORDER BY event_date", tuple(years))]
    return [("SELECT v.vendor, v.sells, v.paid, v.payments, v.first_payment, v.last_payment, (SELECT GROUP_CONCAT(b.name || ' (' || "
             "b.role || ')', '; ') FROM business_owners b WHERE b.business = v.vendor AND b.name <> '') AS owner_or_officer, "
             "v.measure_id, v.source_file, v.page_number, v.note FROM vendor_totals v WHERE v.kind = 'seller' ORDER BY v.paid DESC",
             ())]


# Ties between people, firms and posts (boc_connections.py, boc_landuse.py)
_CONNECTION_WORDS = re.compile(
    r"(?i)\binner\s+circle|\bconnect(?:ed|ions?)\b|\bties?\b|\btied\b|\brelationships?\b|\bappoint(?:ed|ments?|ees?|s)?\b|"
    r"\bbenefit\w*|\brecurring\b|\b(?:planning|zoning)\s+board\b[^?]*\bvot\w+|\bfavou?rs?\b|\bdo(?:es|ing)?\s+business\s+with\b")


def connection_sql(q: str) -> list[tuple[str, tuple]]:
    """Appointments, recurring firms, land-use votes and gifts by named people, for the names a question gives; with none
    given, the firms ranked by what they were paid and every appointment on file."""
    appt = ("SELECT post, person, appointed_by, start, ends, measure_id, ayes, nays, abstentions, quote, source_file, page_number, "
            "note FROM appointments")
    rec = "SELECT name, kind, does, owners, payments, paid, measures, ayes, nays, abstentions, abstained, gifts, given, given_to FROM recurring_names"
    out: list[tuple[str, tuple]] = []
    for t in business_terms(q):
        p = f"%{t}%"
        out.append((f"{appt} WHERE person LIKE ? OR post LIKE ? ORDER BY start", (p, p)))
        out.append((f"{rec} WHERE name LIKE ? OR owners LIKE ? ORDER BY paid DESC", (p, p)))
        out.append(("SELECT person, basis, post, member_key, gift_date, amount, elec_employer, elec_town, sheet_row, 'match on the name "
                    "only' AS match_basis FROM named_person_gifts WHERE person LIKE ? OR post LIKE ? ORDER BY gift_date", (p, p)))
        out.append(("SELECT name, capacity, detail, source_file, page_number, CASE document_type WHEN 'township_record' THEN 'official "
                    "Township record' ELSE 'outside record' END AS provenance FROM people_names WHERE name LIKE ? ORDER BY name, capacity",
                    (p,)))
        out.append(("SELECT a.firm, a.person, a.role, i.meeting_date, i.matter, i.decision, i.tally, i.source_file, i.page_number FROM "
                    "land_use_appearances a JOIN land_use_items i ON i.matter_id = a.matter_id WHERE a.firm LIKE ? OR a.person LIKE ? "
                    "ORDER BY i.meeting_date", (p, p)))
    if out:
        return out
    return [(f"{rec} ORDER BY paid DESC", ()),
            (f"{appt} ORDER BY post, start", ())]


# What a meeting named by its date took up ('What ordinances were introduced at the November 5, 2026 meeting?')
_MEETING_WORDS = re.compile(r"(?i)\b(?:meeting|agenda|introduc\w*|adopt\w*|pass(?:ed)?|approv\w*|happen\w*|"
                            r"discuss\w*|took\s+up|consider\w*|voted\s+on|on\s+the\s+table)\b")


def meeting_sql(q: str) -> list[tuple[str, tuple]]:
    """For a question naming a meeting by its date: the agenda's items, the ordinances whose own headers give that
    date (introduced, heard or adopted), the roll calls recorded that day and the documents posted for it. An
    agenda does not list everything: on 2026-11-05 Ordinance 3629 was introduced though the agenda lists only
    3627 and 3628, so the ordinance headers are read as well."""
    days = _dates_in(q)
    if not days or not _MEETING_WORDS.search(q):
        return []
    out: list[tuple[str, tuple]] = []
    for d in days:
        if re.search(r"(?i)\bintroduc\w+", q) and re.search(r"(?i)\bordinances\b", q):   # every one of these must be in the answer
            out.append((must_name("SELECT ord_no, introduced_on AS meeting_date, substr(title,1,200) AS title, source_file, page_number "
                                  "FROM ordinance_headers WHERE file_kind = 'intro' AND introduced_on = ? ORDER BY ord_no", "ord_no"), (d,)))
        out.append(("SELECT meeting_date, measure_id, item_type, sponsor, description, source_file, page_number "
                    "FROM agenda_items WHERE meeting_date = ? ORDER BY item_type, measure_id", (d,)))
        out.append(("SELECT ord_no, file_kind, introduced_on, public_hearing, adopted_on, substr(title,1,200) AS title, "
                    "source_file, page_number FROM ordinance_headers WHERE ? IN (introduced_on, public_hearing, adopted_on) "
                    "ORDER BY ord_no, file_kind", (d,)))
        out.append(("SELECT measure_id, action, vote, COUNT(*) AS n, group_concat(commissioner, ', ') AS members, "
                    "MIN(source_file) AS source_file, MIN(page_number) AS page_number FROM votes WHERE meeting_date = ? "
                    "GROUP BY measure_id, action, vote ORDER BY measure_id", (d,)))
        out.append(("SELECT document_type, title, source_file, page_count FROM processed_files WHERE meeting_date = ? "
                    "ORDER BY document_type, source_file", (d,)))
        # notices that name the date in words: a Sunshine notice that the meeting was moved or continued ('the April
        # 7, 2026, 7:00 p.m. regular meeting ... has been continued to April 20, 2026 at 6:30 p.m.')
        day = dt.date.fromisoformat(d)
        words = f"{day:%B} {day.day}, {day.year}"
        out.append(("SELECT f.document_type, f.title, p.source_file, p.page_number, substr(p.text, max(1, instr(p.text, "
                    "?) - 250), 700) AS passage FROM pages p JOIN processed_files f USING (source_file) WHERE "
                    "f.document_type IN ('public_notice', 'news') AND p.text LIKE ? AND f.title NOT LIKE '%Schedule%' "
                    "ORDER BY f.document_type DESC, p.source_file", (words, f"%{words}%")))
        out.append(("SELECT r.source_file, MIN(r.page_number) AS first_page, MAX(r.page_number) AS last_page, r.same_as, "
                    "'these pages of the posted transcript are an earlier meeting''s transcript again: nothing on them was "
                    "said or voted at this meeting' AS what_this_row_is FROM repeated_pages r JOIN processed_files f USING "
                    "(source_file) WHERE f.meeting_date = ? GROUP BY r.source_file, r.same_as", (d,)))
    return out


# A member out of the room on a vote, or asking to be recorded on one: 'Did a commissioner ask the clerk to mark him
# yes on resolutions he missed?' (Scarpelli, 2025-07-01 p.129: 'can you mark me yes on the resolutions I missed')
_ABSENT_VOTE_WORDS = re.compile(r"(?i)\b(?:stepped\s+out|out\s+of\s+the\s+room|left\s+the\s+room|mark(?:ed)?\s+(?:\w+\s+)?"
                                r"(?:down\s+)?(?:as\s+)?(?:a\s+)?(?:yes|aye)|recorded\s+as\s+(?:voting|yes|aye)|missed\s+"
                                r"(?:the\s+|a\s+)?(?:votes?|resolutions?|roll\s*calls?)|sources?\s+disagree|conflict\w*)\b")


# Template queries whose rows ARE the answer: the self-audit fails a draft that leaves out a value of the named column
# and the retry is told which ones. The model once answered the marked-yes question with the request's words but
# without the two resolutions it covered (RES 167-25 and 168-25, 2025-07-01), and its own audit passed the draft.
MUST_NAME: dict[str, str] = {}


def must_name(sql: str, column: str) -> str:
    """Register `sql` as a query whose every `column` value the answer must name; returns the SQL unchanged."""
    MUST_NAME[" ".join(sql.split())] = column
    return sql


_HYPHENS = re.compile(r"[\u2010-\u2015\u2212]")


def uncovered(draft: DraftAnswer, sql: list[dict]) -> list[str]:
    """The values of a must-name column (with their meeting dates) that the draft's answer and claims never mention.
    A measure counts as named by its number: 'RES 167-25' by '167-25', so 'Resolution 167-25' names it."""
    said = _HYPHENS.sub("-", draft.answer + "\n" + "\n".join(c.statement for c in draft.claims))
    missing: list[str] = []
    for r in sql:
        column = MUST_NAME.get(" ".join(r["sql"].split()))
        for row in r["rows"] if column else []:
            value = row.get(column)
            if not isinstance(value, str) or not value.strip():
                continue
            key = re.sub(r"^(?:RES|ORD)\s+", "", value.strip())
            if not re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", said):
                item = f"{value} ({row['meeting_date']})" if row.get("meeting_date") else value
                if item not in missing:
                    missing.append(item)
    return missing


def absent_vote_sql(q: str) -> list[tuple[str, tuple]]:
    """Votes the signed form records for a member the transcript shows out of the room, and the transcript passages
    where a member asks the clerk to mark a yes vote."""
    if not _ABSENT_VOTE_WORDS.search(q):
        return []
    asked = ("SELECT f.meeting_date FROM pages p JOIN processed_files f ON f.source_file = p.source_file "
             "WHERE f.document_type = 'minutes' AND (lower(p.text) LIKE '%mark me yes%' OR lower(p.text) LIKE "
             "'%mark me down as yes%' OR lower(p.text) LIKE '%mark me as yes%')")
    return [# the measures a member missed at the meetings where they asked to be marked yes (RES 167-25 and 168-25,
            # 2025-07-01): the answer must name them
            (must_name("SELECT meeting_date, measure_id AS measure, commissioner, raw_text AS transcript_vs_signed_form, "
                       "'the transcript and the signed form disagree on this member''s vote, at a meeting whose minutes "
                       "record a request to be marked yes' AS what_this_row_is, source_file, page_number FROM "
                       f"vote_exceptions WHERE reason = 'source_conflict' AND meeting_date IN ({asked}) "
                       "ORDER BY meeting_date, measure_id", "measure"), ()),
            ("SELECT meeting_date, measure_id, commissioner, raw_text, source_file, page_number FROM vote_exceptions "
             "WHERE reason = 'source_conflict' ORDER BY meeting_date", ()),
            ("SELECT p.source_file, p.page_number, substr(p.text, max(1, instr(lower(p.text), 'mark me') - 220), 460) "
             "AS words FROM pages p JOIN processed_files f ON f.source_file = p.source_file "
             "WHERE f.document_type = 'minutes' AND lower(p.text) LIKE '%mark me%' AND (lower(p.text) LIKE '%mark me yes%' "
             "OR lower(p.text) LIKE '%mark me down as yes%' OR lower(p.text) LIKE '%mark me as yes%') "
             "ORDER BY p.source_file", ())]


def heuristic_route(question: str) -> Route:
    v, d = bool(_VOTE_WORDS.search(question)), bool(_DOC_WORDS.search(question))
    if _ABSENT_VOTE_WORDS.search(question):
        return Route.BOTH            # the disagreements and requests (SQL) and the transcript's words (documents)
    if _dates_in(question) and _MEETING_WORDS.search(question):
        return Route.BOTH            # the meeting's agenda and roll calls (SQL) and what was said (documents)
    if (_CAMPAIGN_WORDS.search(question) or _MONEY_WORDS.search(question) or _PO_IN_Q.search(question)
            or _AUDIT_WORDS.search(question) or _OFFICIAL_WORDS.search(question)
            or _LEVY_WORDS.search(question) or _DISCLOSURE_WORDS.search(question)
            or _ELECTION_WORDS.search(question) or _PLANNING_WORDS.search(question)
            or _BOARDS_WORDS.search(question) or _NOTICE_WORDS.search(question)
            or _CHANGE_ORDER_WORDS.search(question) or _BID_WORDS.search(question)
            or _CONFLICT_WORDS.search(question) or _ROSTER_WORDS.search(question)
            or _BUSINESS_WORDS.search(question) or _CONNECTION_WORDS.search(question)):
        return Route.BOTH
    if _MEMBER_WORDS.search(question) or re.search(r"(?i)\b(?:resolution|res\.?|ordinance|ord\.?)\s*(?:no\.?|number|#)?\s*\d", question):
        return Route.BOTH
    if (v and d) or _CITE_IN_Q.search(question):  # a statute number: its text (docs) + history (SQL)
        return Route.BOTH
    if v:
        return Route.SQL_VOTES
    return Route.RAG_DOCS


# ---------------------------------------------------------------------------
# Evidence gathering
# ---------------------------------------------------------------------------

class SqlPlan(BaseModel):
    queries: list[str] = Field(description="Read-only SELECT statements that retrieve the rows needed to answer")


def _known_commissioners() -> list[str]:
    try:
        return [r["commissioner"] for r in run_readonly_select("SELECT DISTINCT commissioner FROM votes")]
    except Exception:
        return []


_COMMON_CAPS = set("""what when where which who whom whose why how does did do is was were are the and for with that this
from about into many much there their have has any all vote voted votes board commissioner commissioners township
nutley meeting meetings record records tell show give list mayor deputy resolution resolutions ordinance ordinances
january february march april may june july august september october november december monday tuesday wednesday
thursday friday saturday sunday essex county jersey state public affairs safety works revenue finance parks
property department director clerk minutes agenda agendas contract contracts according website roster biography
page pages notice notices list serving served carmen peter joanne mauro thomas joseph alphonse steven john""".split())


_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]


def _dates_in(q: str) -> list[str]:
    """ISO dates written in the question: 'May 19, 2020', '5/19/2020', '2020-05-19'."""
    out = []
    for mon, day, year in re.findall(r"\b(" + "|".join(_MONTHS) + r")\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", q, re.I):
        out.append(f"{year}-{_MONTHS.index(mon.lower()) + 1:02d}-{int(day):02d}")
    for m_, d_, y_ in re.findall(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", q):
        out.append(f"{y_}-{int(m_):02d}-{int(d_):02d}")
    out += re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", q)
    return out


_WHY_WORDS = re.compile(r"(?i)\bwhy\b|\breasons?\b|abst[ae]|recus|conflict|\bnays?\b|\bvot\w*\s+(?:no|against)\b|\bno\s+votes?\b|"
                        r"oppos|\bagainst\b")


def words_sql(q: str, names: list[str], measures: list[str], value: str | None, years: list[str],
              terms: list[str]) -> list[tuple[str, tuple]]:
    """What members said (or the clerk typed) at an abstention or a vote against, and votes against one item of a list."""
    if not _WHY_WORDS.search(q):
        return []
    cols = ("SELECT meeting_date, measure_id, commissioner, vote, kind, speaker, words, reason, source_file, page_number "
            "FROM vote_words WHERE ")
    where, params = [], []
    if measures:
        where.append("measure_id IN (%s)" % ",".join("?" * len(measures)))
        params += measures
    if names:
        where.append("commissioner IN (%s)" % ",".join("?" * len(names)))
        params += [n.upper() for n in names]
    if value in ("NAY", "ABSTAIN") and not measures:
        where.append("vote = ?")
        params.append(value)
    if years and not measures:
        where.append("substr(meeting_date, 1, 4) IN (%s)" % ",".join("?" * len(years)))
        params += years
    out = [(cols + (" AND ".join(where) or "reason = 1") + " ORDER BY reason DESC, meeting_date, page_number", tuple(params))]
    for t in [] if measures else terms:           # 'Why did Petracco abstain on the Searle contract?'
        out.append((cols + "(words LIKE ? OR measure_id || meeting_date IN (SELECT measure_id || meeting_date FROM votes WHERE "
                    "measure_summary LIKE ?))" + (" AND commissioner IN (%s)" % ",".join("?" * len(names)) if names else "")
                    + " ORDER BY meeting_date, page_number", (f"%{t}%", f"%{t}%", *[n.upper() for n in names])))
    if measures:      # the spoken answers where the ledger's vote is the signed form's
        out.append(("SELECT meeting_date, measure_id, commissioner, vote, source_file, page_number FROM spoken_votes WHERE measure_id "
                    "IN (%s) ORDER BY meeting_date, page_number" % ",".join("?" * len(measures)), tuple(measures)))
    if value == "NAY" and not measures:
        w2 = ["reason = 'partial_nay'"] + (["commissioner IN (%s)" % ",".join("?" * len(names))] if names else [])
        out.append(("SELECT meeting_date, measure_id, commissioner, raw_text AS voted_no_on_one_item, source_file, page_number FROM "
                    f"vote_exceptions WHERE {' AND '.join(w2)} ORDER BY meeting_date, page_number", tuple(n.upper() for n in names)))
    return out


def template_sql(question: str) -> list[tuple[str, tuple]]:
    """Deterministic SQL for common vote questions (used without an LLM, and as a cross-check)."""
    q = question
    out: list[tuple[str, tuple]] = []
    res = [f"RES {int(a)}-{b}" for a, b in re.findall(r"(?:resolution|res\.?)\s*(?:no\.?|number|#)?\s*(\d{1,3})-(\d{2})", q, re.I)]
    ords = [f"ORD {n}" for n in re.findall(r"ordinance\s*(?:no\.?|number|#)?\s*(\d{3,5})", q, re.I)]
    names = [n for n in _known_commissioners() if re.search(r"\b" + re.escape(n) + r"\b", q, re.I)]
    value = None
    for pat, val in ((r"\bnays?\b|\bno votes?\b|voted no|against|opposed", "NAY"), (r"abstain|recus", "ABSTAIN"),
                     (r"absent", "ABSENT"), (r"\bayes?\b|voted yes|in favou?r", "AYE")):
        if re.search(pat, q, re.I):
            value = val
            break
    years = re.findall(r"\b(20[0-3]\d|19\d\d)\b", q)
    cols = ("meeting_date, measure_id, action, commissioner, vote, measure_match, source_file, page_number, "
            "substr(measure_summary,1,160) AS measure_summary")
    for n in [o.split()[1] for o in ords]:
        out.append(("SELECT ord_no, file_kind, introduced_by, introduced_on, public_hearing, adopted_on, published_final, "
                    "substr(title,1,200) AS title, header_text, source_file, page_number FROM ordinance_headers "
                    "WHERE ord_no = ? ORDER BY file_kind DESC, source_file", (n,)))
        out.append((f"SELECT {cols} FROM votes WHERE measure_id = ? ORDER BY meeting_date, roll_call_seq, commissioner",
                    (f"HEARING ORD {n}",)))
        out.append(("SELECT ord_no, step, meeting_date, hearing_date, words, votes AS roll_call_printed, posted_in, posted_on, "
                    "note, source_file, page_number FROM ordinance_notices WHERE ord_no = ? ORDER BY meeting_date, step", (n,)))
    for mid in res:   # a motion that rescinded the resolution, made without a resolution of its own
        out.append((f"SELECT {cols} FROM votes WHERE measure_id = ? ORDER BY meeting_date, roll_call_seq, commissioner",
                    (f"RESCIND {mid}",)))
        out.append((f"SELECT {_CONTRACT_NOTICE_COLS} FROM contract_notices WHERE measure_id = ? OR original_measure = ? "
                    "ORDER BY meeting_date", (mid, mid)))
    for mid in res + ords:
        out.append(("SELECT meeting_date, measure_id, action, vote, COUNT(*) AS n, group_concat(commissioner, ', ') AS members "
                    "FROM votes WHERE measure_id = ? GROUP BY meeting_date, action, vote ORDER BY meeting_date, vote", (mid,)))
        out.append((f"SELECT {cols} FROM votes WHERE measure_id = ? ORDER BY meeting_date, roll_call_seq, commissioner", (mid,)))
        out.append(("SELECT meeting_date, measure_id, commissioner, reason, raw_text, source_file, page_number "
                    "FROM vote_exceptions WHERE measure_id = ?", (mid,)))
        out.append(("SELECT meeting_date, measure_id, item_type, sponsor, description, source_file, page_number "
                    "FROM agenda_items WHERE measure_id = ? ORDER BY meeting_date", (mid,)))
    law = cited_law(q)   # a statute or State rule named by number: its heading, history, and where the Board cites it
    if law:
        ph = ",".join("?" * len(law))
        out.append((f"SELECT citation, heading, history_note, version FROM law_sections WHERE citation IN ({ph})", tuple(law)))
        for t, c, n in _CITE_IN_Q.findall(q):
            out.append(("SELECT text FROM law_history WHERE first_section = ?", (f"{t}:{c}-{n}",)))
        out.append(("SELECT meeting_date, measure_id, source_file, page_number, citation, substr(quote,1,200) AS quote "
                    f"FROM law_citations WHERE normalized IN ({ph}) ORDER BY meeting_date", tuple(law)))
    # a distinctive word ('Sirchie', 'Greco', 'LaRoche') names the measure when no number is given
    terms = [w for w in re.findall(r"\b[A-Z][a-zA-Z]{3,}\b", q)
             if w.upper() not in {n.upper() for n in names} and w.lower() not in _COMMON_CAPS]
    if terms and not (res or ords):
        for t in terms:
            w2, p2 = ["measure_summary LIKE ?"], [f"%{t}%"]
            if names:
                w2.append("commissioner IN (%s)" % ",".join("?" * len(names)))
                p2 += [n.upper() for n in names]
            out.append((f"SELECT {cols} FROM votes WHERE {' AND '.join(w2)} ORDER BY meeting_date, roll_call_seq",
                        tuple(p2)))
    out += words_sql(q, names, res + ords, value, years, terms)
    profile = not (res or ords) and (bool(_MEMBER_WORDS.search(q)) or bool(names and not value and not terms))
    if profile:
        # who held which office, and when; each row carries the appointing quote
        where, params = [], []
        if names:
            where.append("member_key IN (%s)" % ",".join("?" * len(names)))
            params += [n.upper() for n in names]
        offices = [o for o in ("Public Affairs", "Revenue and Finance", "Public Safety", "Public Works",
                               "Parks and Public Property") if re.search(o.replace(" and ", r"\s+(?:and|&)\s+"), q, re.I)]
        if offices:
            where.append("office IN (%s)" % ",".join("?" * len(offices)))
            params += [f"Director of {o}" for o in offices]
        elif re.search(r"\bmayor\b", q, re.I) and not re.search(r"\bdirector|department", q, re.I):
            where.append("office = 'Mayor'")
        days = _dates_in(q)
        if days:
            where.append("(" + " OR ".join(["(start_date <= ? AND (end_date IS NULL OR end_date > ?))"] * len(days)) + ")")
            for d in days:
                params += [d, d]
        elif years:
            where.append("start_date <= ? AND (end_date IS NULL OR end_date > ?)")
            params += [f"{max(years)}-12-31", f"{min(years)}-01-01"]
        w = (" WHERE " + " AND ".join(where)) if where else ""
        out.append(("SELECT office, person, start_date, end_date, note, quote, source_file, page_number "
                    f"FROM member_offices{w} ORDER BY start_date, office", tuple(params)))
        out.append(("SELECT member_key, person, start_date, end_date, quote, source_file, page_number FROM member_terms"
                    + (" WHERE member_key IN (%s)" % ",".join("?" * len(names)) if names else "")
                    + " ORDER BY member_key, start_date", tuple(n.upper() for n in names)))
        # service before the online records (2008), as said on the record
        out.append(("SELECT member_key, person, said_on, speaker, quote, source_file, page_number FROM member_history"
                    + (" WHERE member_key IN (%s)" % ",".join("?" * len(names)) if names else "")
                    + " ORDER BY member_key, said_on", tuple(n.upper() for n in names)))
        out += roster_sql(names, years)
    for n in names if profile else []:
        # a member's whole voting record at a glance: how often each value, first and last vote, dissents
        out.append(("SELECT commissioner, vote, COUNT(*) AS n, MIN(meeting_date) AS first_date, "
                    "MAX(meeting_date) AS last_date FROM votes WHERE commissioner = ? GROUP BY vote", (n.upper(),)))
        if not value:
            out.append((f"SELECT {cols} FROM votes WHERE commissioner = ? AND vote IN ('NAY','ABSTAIN') "
                        "ORDER BY meeting_date", (n.upper(),)))
    if not (res or ords) and (names or value) and not (profile and not value):
        where, params = [], []
        if names:
            where.append("commissioner IN (%s)" % ",".join("?" * len(names)))
            params += [n.upper() for n in names]
        if value:
            where.append("vote = ?")
            params.append(value)
        if years:
            where.append("substr(meeting_date,1,4) IN (%s)" % ",".join("?" * len(years)))
            params += years
        w = " AND ".join(where)
        out.append((f"SELECT commissioner, vote, COUNT(*) AS n FROM votes WHERE {w} GROUP BY commissioner, vote "
                    "ORDER BY commissioner", tuple(params)))
        out.append((f"SELECT {cols} FROM votes WHERE {w} ORDER BY meeting_date", tuple(params)))
    if _MONEY_WORDS.search(q) or _PO_IN_Q.search(q):
        out += payment_sql(q, years)
    if _CAMPAIGN_WORDS.search(q):
        out += contribution_sql(q, names)
        who = " WHERE member_key IN (%s)" % ",".join("?" * len(names)) if names else ""
        out.append(("SELECT person, election, jurisdiction, office, party, elec_eid, total_contributions, "
                    "total_expenses, filings, first_filing, last_filing, source_file, page_number, quote, "
                    "'outside record supplied by the user; not a Township document and not verified against ELEC' "
                    f"AS provenance FROM campaign_finance{who} ORDER BY member_key, election_year DESC, election",
                    tuple(n.upper() for n in names)))
    if _DISCLOSURE_WORDS.search(q):
        out += disclosure_sql(q, names, years)
    if _ELECTION_WORDS.search(q):
        out += election_sql(q, names, years)
    if _PLANNING_WORDS.search(q):
        out += planning_sql(q, names, years)
    if _BOARDS_WORDS.search(q):
        out += boards_sql(q, names, years)
    if _NOTICE_WORDS.search(q):
        out += notices_sql(q, years)
    if _BUSINESS_WORDS.search(q) and not (res or ords):
        out += business_sql(q, years)
    if _CONNECTION_WORDS.search(q) and not (res or ords):
        out += connection_sql(q)
    if not profile and _ROSTER_WORDS.search(q):
        out += roster_sql(names, years)
    if names and re.search(r"abstain|abstention|recus|exception|bill\s*list|\bbills?\b|\bitems?\b|\bnays?\b|"
                           r"vot\w*\s+(?:no|against)\b|\bno\s+votes?\b|oppos", q, re.I):
        # 'Aye, with the exception of Item Number 25-00890, which I abstain on.' -- the AYE is in votes; the
        # abstention on part of the measure is kept word for word in vote_exceptions
        out.append(("SELECT meeting_date, measure_id, commissioner, raw_text, source_file, page_number "
                    "FROM vote_exceptions WHERE reason IN ('partial_abstention', 'partial_exception', 'partial_nay') AND commissioner IN (%s) "
                    "ORDER BY meeting_date" % ",".join("?" * len(names)), tuple(n.upper() for n in names)))
        # ... and the item itself: the P.O. number the member named, looked up on that meeting's bill list
        out.append(("SELECT e.meeting_date, e.commissioner, p.po_number, p.vendor, p.amount, e.raw_text, "
                    "e.source_file AS minutes_file, e.page_number AS minutes_page, p.source_file AS bill_list_file, "
                    "p.page_number AS bill_list_page FROM vote_exceptions e JOIN payments p "
                    "ON p.meeting_date = e.meeting_date AND p.po_number IS NOT NULL AND (instr(e.raw_text, p.po_number) > 0 OR "
                    "instr(e.raw_text, substr(p.po_number, 1, 2) || substr(p.po_number, 4)) > 0) "
                    "WHERE e.reason IN ('partial_abstention', 'partial_exception', 'partial_nay') AND e.commissioner IN (%s) "
                    "ORDER BY e.meeting_date"
                    % ",".join("?" * len(names)), tuple(n.upper() for n in names)))
    out += contract_sql(q, years, res)
    out += opinion_sql(q)
    out += audit_sql(q, names, years)
    out += levy_sql(q, years)
    out += meeting_sql(q)
    out += absent_vote_sql(q)
    return out


@functools.lru_cache(maxsize=1)
def _contract_firms() -> tuple[tuple[str, tuple[str, ...]], ...]:
    """(name as stored, its distinctive words) for the firms in the change-order and bidding tables."""
    out = []
    for sql in ("SELECT DISTINCT contractor AS n FROM change_orders", "SELECT DISTINCT firm AS n FROM bid_actions WHERE firm IS NOT NULL"):
        try:
            rows = run_readonly_select(sql, max_rows=10_000)
        except Exception:  # tables not built yet
            continue
        out += [(r["n"], tuple(t for t in re.findall(r"[A-Z0-9]+", r["n"].upper())
                               if len(t) >= 4 and t not in _GENERIC_VENDOR_WORDS)) for r in rows]
    return tuple(dict.fromkeys(out))


def contract_sql(q: str, years: list[str], measures: list[str]) -> list[tuple[str, tuple]]:
    """Change orders and bidding (boc_contracts.py): the rows for the resolutions, firms or years a question names."""
    out: list[tuple[str, tuple]] = []
    cols = ("meeting_date, measure_id, contractor, purpose, CASE professional WHEN 1 THEN 'professional or consulting services "
            "(exempt from the 20 percent limit)' ELSE 'other' END AS kind_of_contract, change_amount, award_measure, "
            "original_amount, earlier_orders, new_total, percent_of_original, list_year AS on_yearly_list_for, approval, note, "
            "quote, source_file, page_number")
    bids = ("meeting_date, measure_id, kind, what, subject, firm, amount, reason, quote, said, said_file, said_page, "
            "approval, source_file, page_number")
    if measures:
        ph = ",".join("?" * len(measures))
        out.append((f"SELECT {cols} FROM change_orders WHERE measure_id IN ({ph}) OR award_measure IN ({ph}) "
                    "ORDER BY meeting_date", (*measures, *measures)))
        out.append((f"SELECT {bids} FROM bid_actions WHERE measure_id IN ({ph})", tuple(measures)))
    asked_orders, asked_bids = bool(_CHANGE_ORDER_WORDS.search(q)), bool(_BID_WORDS.search(q))
    if measures or not (asked_orders or asked_bids):
        return out
    words = set(re.findall(r"[A-Z0-9]+", q.upper()))
    firms = [n for n, toks in _contract_firms() if toks and (toks[0] in words or len(set(toks) & words) >= 2)]
    yf = " AND substr(meeting_date,1,4) IN (%s)" % ",".join("?" * len(years)) if years else ""
    if asked_orders:
        ff = " AND contractor IN (%s)" % ",".join("?" * len(firms)) if firms else ""
        over = bool(re.search(r"(?i)\b(?:20|twenty)\s*(?:%|per)|\bmost\b|largest|biggest|highest|exceed|\bover\b", q))
        order = "percent_of_original DESC" if over and not firms else "meeting_date, measure_id"
        only = " AND percent_of_original > 20 AND replaced_by IS NULL" if over and not firms else ""
        out.append((f"SELECT {cols} FROM change_orders WHERE 1=1{ff}{yf}{only} ORDER BY {order}",
                    (*firms, *years)))
        if over or re.search(r"(?i)\blists?\b|\breport\w*|\bstate\b|\bbudget", q):
            ys = tuple(int(y) for y in years)
            lf = " WHERE list_year IN (%s)" % ",".join("?" * len(ys)) if ys else ""
            out.append((f"SELECT list_year, state, box, rows_listed, source_file, page_number FROM change_order_list_pages{lf} "
                        "ORDER BY list_year, source_file", ys))
            out.append(("SELECT list_year, contractor, project, measure_id, change_amount, original_amount, adjusted_total, "
                        f"percent_printed, source_file, page_number FROM change_order_lists{lf} ORDER BY list_year, row_no",
                        ys))
    if asked_bids:
        ff = " AND firm IN (%s)" % ",".join("?" * len(firms)) if firms else ""
        out.append((f"SELECT {bids} FROM bid_actions WHERE 1=1{ff}{yf} ORDER BY meeting_date", (*firms, *years)))
    return out


def opinion_sql(q: str) -> list[tuple[str, tuple]]:
    """The Local Finance Board's published ethics opinions on the kind of conflict a question describes."""
    if not (_CONFLICT_WORDS.search(q) or _OPINION_IN_Q.search(q)):
        return []
    topics = [t for pat, t in _OPINION_TOPICS if pat.search(q)]
    tf = " AND title_name IN (%s)" % ",".join("?" * len(topics)) if topics else ""
    return [("SELECT citation, title_name AS topic, heading AS question_presented, history_note AS boards_opinion, version, "
             "'the State board''s answer to another official''s question, names removed; it is not about Nutley' AS caution "
             f"FROM law_sections WHERE corpus = 'LFB'{tf} ORDER BY title_name, section", tuple(topics))]


def levy_sql(q: str, years: list[str]) -> list[tuple[str, tuple]]:
    """The amount raised by taxation for municipal purposes (budget line 07-190), read from each budget document
    (boc_finance.py), with the page and the verbatim line it was read from."""
    if not _LEVY_WORDS.search(q):
        return []
    yrs = tuple(int(y) for y in years)
    yf = " WHERE budget_year IN (%s)" % ",".join("?" * len(yrs)) if yrs else ""
    out = [("SELECT budget_year, stage, amount, source_file, page_number, quote, reads FROM budget_levy"
            f"{yf} ORDER BY budget_year DESC, stage", yrs)]
    if re.search(r"(?i)school|county|total|whole|share|split|where\s+.*go|property\s+tax", q):
        out.append(("SELECT levy_year, item, amount, source_file, page_number FROM tax_levy_split"
                     + (" WHERE levy_year IN (%s)" % ",".join("?" * len(yrs)) if yrs else "")
                     + " ORDER BY levy_year DESC, item", yrs))
    if re.search(r"(?i)\bcap\b|exclusion|health\s+(?:insurance|benefits)|pension|debt\s+service|why|increase", q):
        out.append(("SELECT budget_year, item, amount, source_file, page_number FROM budget_levy_cap"
                     f"{yf} ORDER BY budget_year DESC, item", yrs))
    return out


def audit_sql(q: str, names: list[str], years: list[str]) -> list[tuple[str, tuple]]:
    """The Township's annual audits (boc_finance.py): the auditor's recommendations, what became of the prior
    year's, and the Officials in Office schedule (who was Mayor, which department each commissioner directed,
    the clerk / CFO / attorney / magistrate), each row with its audit file and page."""
    out: list[tuple[str, tuple]] = []
    yrs = tuple(int(y) for y in years)
    yf = " AND audit_year IN (%s)" % ",".join("?" * len(yrs)) if yrs else ""
    if _AUDIT_WORDS.search(q):
        out.append(("SELECT audit_year, item, text, source_file, page_number FROM audit_recommendations "
                    f"WHERE 1=1{yf} ORDER BY audit_year DESC, CAST(item AS INTEGER)", yrs))
        out.append(("SELECT audit_year, text, source_file, page_number FROM audit_corrective_action "
                    f"WHERE 1=1{yf} ORDER BY audit_year DESC", yrs))
    if names and (_MEMBER_WORDS.search(q) or _OFFICIAL_WORDS.search(q) or _AUDIT_WORDS.search(q)):
        out.append(("SELECT audit_year, name, title, source_file, page_number FROM audit_officials "
                    "WHERE member_key IN (%s)%s ORDER BY audit_year, line_no" % (",".join("?" * len(names)), yf),
                    tuple(n.upper() for n in names) + yrs))
    elif _OFFICIAL_WORDS.search(q):
        role = _OFFICIAL_WORDS.search(q).group(0)
        title_like = {"cfo": "%Chief Financial%", "mayor": "%Mayor%", "judge": "%Magistrate%",
                      "municipal judge": "%Magistrate%"}.get(role.lower(), f"%{role}%")
        if re.fullmatch(r"(?i)officials?(?: in office)?|commissioners?", role):
            out.append(("SELECT audit_year, name, title, source_file, page_number FROM audit_officials "
                        f"WHERE member_key IS NOT NULL{yf} ORDER BY audit_year, line_no", yrs))
        else:
            out.append(("SELECT audit_year, name, title, source_file, page_number FROM audit_officials "
                        f"WHERE title LIKE ?{yf} ORDER BY audit_year, line_no", (title_like,) + yrs))
    return out


def _sql_literal(v: Any) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def inline_params(sql: str, params: list | tuple) -> str:
    """The query with each ? outside a string literal replaced by its value as an SQL literal: the model copies
    queries into its claims without their parameters ('Incorrect number of bindings supplied', 2026-12-13), so
    it is shown, and its claims are checked with, statements that run as they stand. Unchanged if the count of
    placeholders and values differ."""
    if not params:
        return sql
    out, n, in_str = [], 0, False
    for ch in sql:
        if ch == "'":
            in_str = not in_str
        if ch == "?" and not in_str:
            if n >= len(params):
                return sql
            out.append(_sql_literal(params[n]))
            n += 1
        else:
            out.append(ch)
    return "".join(out) if n == len(params) else sql


def run_sql(queries: list[tuple[str, tuple]]) -> list[dict[str, Any]]:
    results = []
    for sql, params in queries:
        try:
            rows = run_readonly_select(sql, params)
            results.append({"sql": sql, "params": list(params), "rows": rows, "error": None,
                            "provenance": sql_provenance(sql, params, rows)})
        except (ReadOnlyViolation, Exception) as e:  # bad LLM SQL is reported, never executed unsafely
            results.append({"sql": sql, "params": list(params), "rows": [], "error": str(e)[:300]})
    return results


# Questions about what the law requires/permits also retrieve official statute text.
_LEGAL = re.compile(
    r"\b(laws?|statut\w*|legal\w*|N\.?\s?J\.?\s?S\.?\s?A|N\.?\s?J\.?\s?A\.?\s?C|administrative\s+code|change\s+orders?|constitution\w*|requir\w*|allow\w*|permit\w*|"
    r"authori[sz]\w*|prohibit\w*|open public meetings|OPMA|sunshine|OPRA|public records|pay[- ]to[- ]play|"
    r"ethics|conflicts? of interest|recus\w*|bid(?:s|ding)?|procure\w*|quorum|recall|referendum|initiative|"
    r"commission form|walsh act|executive session|closed session|second reading|public hearing|budget law|"
    r"bond law|redevelopment|land use|abatement|PILOT|tax exemption|fair and open|non-fair)\b", re.I)
_CITE_IN_Q = re.compile(r"\b(\d{1,2}[A-Z]{0,2}):(\d+[A-Z]{0,3})-(\d+(?:A(?=\.))?(?:\.\d+)*[a-z]?)\b")
_OPINION_IN_Q = re.compile(r"(?i)\bopinion\s*(?:no\.?|number|#)?\s*(?:LFB-?)?\s*(\d{2}-\d{3})\b")
_TIER = {"cited": 0, "core": 1, "chapter_cited": 2, "general": 3}


def cited_law(question: str) -> list[str]:
    """The citations a question names. 'N.J.A.C. 5:30-11.3' is a State rule and 'N.J.S.A. 40:49-2' a statute; a bare
    number may be either, so both are looked up. A rule's subchapter ('5:30-11') stands for all its sections."""
    out: list[str] = []
    for m in _CITE_IN_Q.finditer(question):
        before = re.sub(r"[\s.]", "", question[max(0, m.start() - 14):m.start()]).upper()
        named = f"{m.group(1)}:{m.group(2)}-{m.group(3)}"
        if not before.endswith("NJAC"):
            out.append(f"N.J.S.A. {named}")
        if not before.endswith("NJSA"):
            out.append(f"N.J.A.C. {named}")
            if "." not in m.group(3):
                try:
                    out += [r["citation"] for r in run_readonly_select(
                        "SELECT citation FROM law_sections WHERE corpus = 'NJAC' AND section LIKE ? ORDER BY rowid",
                        (named + ".%",))]
                except Exception:
                    pass
    out += [f"Local Finance Board Advisory Opinion {n}" for n in _OPINION_IN_Q.findall(question)]
    return list(dict.fromkeys(out))


def _doc(c: Chunk) -> dict[str, Any]:
    return {"source_file": c.source_file, "page_number": c.page_number, "page_end": c.page_end,
            "meeting_date": c.meeting_date, "document_type": c.document_type, "measure_id": c.measure_id,
            "section": c.section, "text": c.text}


def _law_chunks_for(citations: list[str], per_section: int | None = None) -> list[Chunk]:
    out: list[Chunk] = []
    n = per_section if per_section is not None else get_settings().rag_top_k
    for cit in citations:
        try:
            sql = ("SELECT chunk_id, source_file, page_number, page_end, text, section FROM chunks "
                   "WHERE source_file = ? AND document_type = 'law' ORDER BY chunk_id")
            rows = run_readonly_select(sql + (" LIMIT ?" if n else ""), (cit, n) if n else (cit,))
        except Exception:
            continue
        out += [Chunk(chunk_id=r["chunk_id"], text=r["text"], source_file=r["source_file"], page_number=1,
                      page_end=1, meeting_date="", document_type="law", section=r["section"] or "",
                      measure_id="") for r in rows]
    return out


def _tiers(citations: list[str]) -> dict[str, int]:
    if not citations:
        return {}
    try:
        rows = run_readonly_select("SELECT citation, relevance FROM law_sections WHERE citation IN (%s)"
                                   % ",".join("?" * len(citations)), tuple(citations))
    except Exception:
        return {}
    return {r["citation"]: _TIER.get(r["relevance"], 3) for r in rows}


def gather_docs(question: str, k: int | None = None) -> list[dict[str, Any]]:
    """Board records first; official law text when the question is legal or names a statute.

    Law is found three ways: (1) a section number in the question is looked up exactly;
    (2) for legal questions, a law-only search ranked by relevance tier (sections the Board's
    own documents cite come first); (3) statutes cited on the pages of the retrieved Board
    records are attached, so "under what authority" is answered from the record itself."""
    if k is None:
        k = get_settings().rag_top_k
    # outside records stay labelled; they are searched for every question so a lead is not dropped
    board = hybrid_search(question, k=k, exclude_types=("law",))
    law: list[Chunk] = []
    named = cited_law(question)
    exact = _law_chunks_for(named)
    law += exact
    exact_ids = {c.chunk_id for c in exact}
    if _LEGAL.search(question) or named:
        hits = hybrid_search(question, k=k, where={"document_type": "law"})
        tier = _tiers([c.source_file for c in hits])
        hits.sort(key=lambda c: tier.get(c.source_file, 3))  # stable: keeps search order within a tier
        law += hits
        cited: list[str] = []
        for c in board:
            try:
                rows = run_readonly_select(
                    "SELECT DISTINCT normalized FROM law_citations WHERE source_file = ? AND page_number BETWEEN ? AND ? "
                    "AND (normalized LIKE 'N.J.S.A. %' OR normalized LIKE 'N.J.A.C. %')",
                    (c.source_file, c.page_number, c.page_end))
            except Exception:
                rows = []
            cited += [r["normalized"] for r in rows if r["normalized"] not in cited]
        law += _law_chunks_for(cited)
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for c in board + law:
        key = c.chunk_id or f"{c.source_file}:{c.page_number}:{hash(c.text)}"
        if key in seen:
            continue
        seen.add(key)
        d = _doc(c)
        d["id"] = f"E{len(out) + 1}"
        d["exact"] = c.chunk_id in exact_ids  # the question named this section by number
        out.append(d)
    return out


# ---------------------------------------------------------------------------
# Deterministic verification
# ---------------------------------------------------------------------------

def _quote_on(page: str | None, q: str) -> str | None:
    """The quote as the page prints it: the same characters (whitespace/quote marks normalised), or the page's own
    span when the quote differs only in letter case ('ORDINANCE NO. 3575' for 'Ordinance No. 3575')."""
    if page is None:
        return None
    text = normalize_for_match(page)
    if q in text:
        return q
    m = re.search(re.escape(q), text, re.I)
    if m:
        return m.group(0)
    # Two copying slips that change no word: a space the scan left after a hyphen ('6- 01-402-299' copied as
    # '6-01-402-299') and punctuation added at the end of the quote ('$87,000.00.' where the page goes on
    # ', with ...'). The page's own span (spaces after hyphens closed up) is what is shown.
    loose = re.sub(r"(?<=[-\u2013])\s+", "", text)
    lq = re.sub(r"(?<=[-\u2013])\s+", "", q).rstrip(".,;: ")
    if len(lq) >= 8:
        m = re.search(re.escape(lq), loose, re.I)
        if m:
            return m.group(0)
    return _scan_slip_span(text, q)


def _dropped_letter(page_word: str, quote_word: str) -> bool:
    """Whether the page's word is the quote's word with one letter the scan dropped: 'f' for 'of', 'Scapelli' for
    'Scarpelli'. Only a dropped letter, never a changed one ('not' and 'now' are both words), and only where the
    page's word is a lone letter (other than 'a' or 'I') or at least four letters long."""
    p, q = page_word.lower(), quote_word.lower()
    if len(q) != len(p) + 1 or not (len(p) >= 4 or (len(p) == 1 and p not in "ai")):
        return False
    return any(q[:i] + q[i + 1:] == p for i in range(len(q)))


def _scan_slip_span(text: str, q: str) -> str | None:
    """The page's own span for a quote that silently restores a letter the scan dropped: the scan prints 'Record f
    Vote' and the quote 'Record of Vote' (2013-02-05 p.77). The same words in the same order, at most one word in
    five differing that way, and every word with a digit in it identical; the page's text is what is shown, so
    the citation stays verbatim. Quotes under four words are never matched this way."""
    qw = q.split()
    n = len(qw)
    if n < 4:
        return None
    spans = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", text)]
    allowed = max(1, n // 5)
    for i in range(len(spans) - n + 1):
        diff = 0
        for a, (_, _, b) in zip(qw, spans[i:i + n]):
            if a.lower() == b.lower():
                continue
            if re.search(r"\d", a + b) or not _dropped_letter(b, a):
                diff = allowed + 1
                break
            diff += 1
            if diff > allowed:
                break
        if 0 < diff <= allowed:
            return text[spans[i][0]:spans[i + n - 1][1]]
    return None


# A signed form's Record of Vote grid, which a quote cannot tie to members (its columns become runs of names and X's)
_GRID_QUOTE = re.compile(r"(?i)\bRecord\s+o?f\s+Vote\b|\bAbsent\s*/\s*Excused\b|\bNot\s+Voting\b|(?:\bX\s+){2,}")


def _closest_span(text: str | None, q: str) -> str | None:
    """The page's own words closest to a quote that is not on it, for the model to copy when it retries: as many
    words as the quote, give or take three, and at least 60% alike. The 2026-12-20 run quoted 2012-11-20 p.12 as
    'Going to vote yes on the issue and I don't think the cur...'; the page reads 'Going to vote yes on the issue of
    docks and I don't think the current ...'."""
    qw = q.split()
    if len(qw) < 4 or not text:
        return None
    words = text.split()
    low = [w.lower() for w in words]
    sm = difflib.SequenceMatcher(autojunk=False)
    sm.set_seq2([w.lower() for w in qw])
    best, best_r = None, 0.6
    for size in range(max(4, len(qw) - 3), len(qw) + 4):
        for i in range(max(1, len(words) - size + 1)):
            sm.set_seq1(low[i:i + size])
            if sm.real_quick_ratio() <= best_r or sm.quick_ratio() <= best_r:
                continue
            r = sm.ratio()
            if r > best_r:
                best, best_r = " ".join(words[i:i + size]), r
    return best


def _is_transcript(source_file: str) -> bool:
    return "_transcript_" in source_file


def verify_transcript_citation(c: Citation) -> tuple[bool, str, Citation]:
    """A recording quote must be copied from one transcript segment and carry that segment's timestamp and URL."""
    from boc_media import segment_for
    q = normalize_for_match(c.quote)
    if len(q) < 8:
        return False, f"quote too short to verify: {c.quote!r}", c
    seg = segment_for(c.source_file, c.page_number)
    if seg is None:
        return False, f"no transcript segment: {c.source_file} segment {c.page_number}", c
    found = _quote_on(seg["text"], q)
    if found is None:
        return False, (f"quote not found verbatim in {c.source_file} segment {c.page_number} "
                       f"at {seg['timestamp']}: {c.quote[:80]!r}"), c
    if c.timestamp and c.timestamp != seg["timestamp"]:
        return False, (f"timestamp {c.timestamp} does not match segment {c.page_number} "
                       f"({seg['timestamp']}) of {c.source_file}"), c
    if c.recording_url and c.recording_url != seg["url"]:
        return False, f"recording URL does not match {c.source_file}: {c.recording_url}", c
    fixed = Citation(
        source_file=c.source_file, page_number=c.page_number,
        quote=c.quote if found == q else found,
        timestamp=seg["timestamp"], recording_url=seg["url"],
        speaker=seg["speaker"], speaker_basis=seg["speaker_basis"] or "unknown")
    notes = []
    if found != q:
        notes.append("quote matched to the transcript segment's own text")
    if fixed.speaker_basis in (None, "unknown", "automatic"):
        notes.append("speaker attribution is automatic or uncertain")
    return True, "; ".join(notes), fixed


def verify_citation(c: Citation) -> tuple[bool, str, Citation]:
    """Quote must appear verbatim (whitespace/quote-mark normalised) on the cited page.
    If it is on a neighbouring page of the same file, the page number is corrected; if it differs from the page
    only in letter case, the page's own text replaces it, so what is shown is always what the page prints.
    A transcript citation is checked against the stored segment, and must carry the recording URL and timestamp."""
    if _is_transcript(c.source_file) or c.timestamp or c.recording_url:
        return verify_transcript_citation(c)
    q = normalize_for_match(c.quote)
    if len(q) < 8:
        return False, f"quote too short to verify: {c.quote!r}", c
    page = get_page_text(c.source_file, c.page_number)
    for delta in (0, -1, 1, -2, 2):
        text = page if delta == 0 else get_page_text(c.source_file, c.page_number + delta)
        found = _quote_on(text, q)
        if found is None:
            continue
        fixed = Citation(source_file=c.source_file, page_number=c.page_number + delta,
                         quote=c.quote if found == q else found)
        notes = ([f"page corrected {c.page_number}->{fixed.page_number}"] if delta else []) + (
            ["quote matched to the page's own text (letter case, a space after a hyphen, end punctuation, a "
             "letter the scan dropped)"] if found != q else [])
        return True, "; ".join(notes), fixed
    if page is None:
        return False, f"no such page: {c.source_file} p.{c.page_number}", c
    # Say what the page does print, so that a retry can copy it: the closest words on the cited page (or a page
    # beside it), or, for a vote grid, where a member's vote is to be cited instead.
    if _GRID_QUOTE.search(c.quote):
        hint = ("; that is a signed form's Record of Vote grid, whose columns the page's text cannot tie to members: "
                "do not quote it, cite the vote ledger (sql_evidence on votes or vote_exceptions) for each member's vote")
    else:
        near = next((x for d in (0, -1, 1) if (x := _closest_span(
            normalize_for_match(page if d == 0 else get_page_text(c.source_file, c.page_number + d) or ""), q))), None)
        hint = f"; the closest words on the page are {near[:300]!r}" if near else ""
    return False, f"quote not found verbatim on {c.source_file} p.{c.page_number}: {c.quote[:80]!r}{hint}", c


def verify_claims(claims: list[Claim], sql_results: list[dict] | None = None) -> tuple[list[Claim], list[str]]:
    failures: list[str] = []
    out: list[Claim] = []
    template = {" ".join(r["sql"].split()): r["params"] for r in sql_results or [] if r.get("params")}
    for cl in claims:
        if cl.sql_evidence and "?" in cl.sql_evidence:
            params = template.get(" ".join(cl.sql_evidence.split()))
            if params:
                cl = Claim(statement=cl.statement, citations=cl.citations,
                           sql_evidence=inline_params(cl.sql_evidence, params))
        cites = []
        for c in cl.citations:
            ok, msg, fixed = verify_citation(c)
            if ok:
                cites.append(fixed)
            else:
                failures.append(msg)
        sql_ok = False
        if cl.sql_evidence:
            try:
                sql_ok = bool(run_readonly_select(cl.sql_evidence))
                if not sql_ok:
                    failures.append(f"SQL evidence returned no rows: {cl.sql_evidence[:120]}")
            except Exception as e:
                failures.append(f"SQL evidence invalid: {e}")
        if not cites and not sql_ok:
            failures.append(f"claim has no verified evidence: {cl.statement[:100]!r}")
        out.append(Claim(statement=cl.statement, citations=cites, sql_evidence=cl.sql_evidence if sql_ok else None))
    return out, failures


# ---------------------------------------------------------------------------
# LLM (Gemini via LangChain)
# ---------------------------------------------------------------------------

SYSTEM_RULES = """You answer questions about the Township of Nutley, NJ Board of Commissioners using ONLY the
evidence provided (document excerpts and read-only SQL results from the official records).
Follow every connection the evidence shows: names, firms, votes, gifts, appointments, addresses and later
records. When the question is broad, work through the records as far as they go and say what is still missing.
Rules:
- Every factual claim must cite either (a) source_file + page_number + a quote copied EXACTLY,
  character for character, from that page of the excerpt (pages are marked [[p.N]]), or
  (b) sql_evidence: the exact SQL text that produced the supporting rows.
- Meeting recordings are transcribed (document_type 'transcript', source_file like
  '2026-06-16_transcript_….txt'). Each page is one segment. The excerpt marks the offset as
  [[HH:MM:SS]], and the excerpt begins with the recording URL. Cite source_file, page_number
  (the segment), timestamp, recording_url, and a quote copied exactly from that segment's words.
  Do not cite a recording by a PDF page. A speaker label marked automatic or unknown is not
  confirmed: say the attribution is automatic or uncertain. Treat the speaker as confirmed only
  when the label says self_named or minutes (the speaker named themselves, or that meeting's
  minutes print the same words beside the name). A machine transcript can mishear a word; when
  the minutes of the same meeting are online, prefer the minutes for a vote or a formal action
  and use the recording for what was said.
- Never guess dates, ordinance or resolution numbers, names, amounts or vote totals.
- If the evidence does not answer the question, set insufficient_evidence=true and say what is missing.
- Votes: AYE/NAY/ABSTAIN/ABSENT only. Rows from vote_exceptions are NOT votes: report them as unclear,
  missing or conflicting records, naming the measure, its meeting date and what each record shows (a
  source_conflict row such as 'transcript=ABSENT certified=AYE' means the transcript and the signed form
  disagree). measure_match='certified_record' is the official signed record.
- A signed vote form's grid ('Record of Vote ... Yes X X') is printed in columns that the page's text cannot tie
  to members: support how a member voted on a signed form with the ledger query (sql_evidence on votes or
  vote_exceptions), never with a quote from the grid.
- A vote with measure_match='printed_in_notice' (vote_basis='legal_notice') is the roll call the Clerk's published notice
  of adoption prints; the meeting's minutes are not online. Say that it comes from the notice.
- Resolution numbers can repeat across dates; always state the meeting date with a measure.
- Answer questions about motives, incentives, connections and who benefitted directly, from the evidence: who
  sponsored, moved and voted for what; contracts, amounts and vendors; gifts and their dates beside the awards; disclosed
  business interests, employers and family ties; recusals, abstentions and votes cast without one; appointments; and
  statements made on the record, quoted and attributed to the speaker. State the connections and patterns these show,
  each with its citation.
- A vote's meeting_date is the day it was cast: a continued meeting is its own date even when its
  transcript is filed with the earlier meeting. Say when a measure was voted on more than once.
- Explain WHY a vote happened (or failed) only from the record: the discussion before the roll call,
  the measure's own WHEREAS clauses, and the statute it cites. Quote them.
- Offices and membership come from member_offices / member_terms (each row quotes the appointing
  record). Ordinance dates come from ordinance_headers (an 'intro' copy shows only SCHEDULED dates; a
  'minutes' row is the ordinance as printed inside a meeting's minutes, 2010-2015: its hearing date is the one
  printed there, scheduled unless the row has adopted_on).
- If the minutes of a meeting are not online, say so rather than inferring what happened there.
- Quote only from the document excerpts ([E...] blocks). An SQL row's source_file and page_number are not text:
  support a claim about a row with sql_evidence, or quote that page if it is given as an excerpt.
- When the question is about a particular document (an audit, a budget, an ordinance, a meeting's minutes), cite
  that document itself when it is in the evidence, before any later record that quotes or summarises it.
- When asked whether something happened, give every instance the evidence shows, each with its date, the people
  involved and the measure numbers it concerns (for a member marked yes on votes they missed, which measures).
- Give amounts exactly as the evidence prints them, with cents where it has them; when two records give the same
  amount, use and cite the more precise one.
- Rows or excerpts from an outside record (source_file starting 'outside_', the campaign_* tables) are data the
  user supplied, not Township documents: call them an outside record whenever you use them.
- Each query result states its provenance (official Township record, outside record, or both). Queries may join Township
  tables with outside-record tables: say which facts come from which side.
- News releases (document_type 'news', source_file like '2025-03-06_news_20893.html') are statements the
  Township posted on its website, dated by their 'Published on' line. Call them the Township's statement or
  announcement; they are not Board actions, votes or minutes, and a vote or adoption still needs a Board record.
- Planning Board records (document_type 'planning_board', source_file like '2024-01-03_planning_board_PB_Minutes_...')
  are the Planning Board's own agendas, minutes, resolutions and hearing papers, dated by its meeting. The Mayor and
  one commissioner sit on that board, so its minutes show their attendance and votes there; say "at the Planning
  Board" and never count those votes as Board of Commissioners votes.
- Other boards' records (document_type 'other_board'; the title names the board: Zoning Board of Adjustment,
  Historic Preservation Commission, Rent Leveling Board, Shade Tree Commission) are those boards' own agendas, minutes
  and resolutions. They are not the Board of Commissioners: name the board, and never present their decisions as
  the Board of Commissioners'. Residents' property applications posted with those records are stored
  and may be cited; they are those boards' papers, not Board of Commissioners actions.
- Township website pages (document_type 'township_page', source_file like 'undated_township_page_...html') are
  what the Township publishes about itself: the roster of commissioners and the list of mayors since 1912 (also
  in the township_roster table, years exactly as printed), each commissioner's biography, the form of government.
  Call them the Township's website; a biography is the Township's own description of its official, not a Board
  record, and where it differs from the minutes, give both.
- Public notices (document_type 'public_notice', titles beginning with the page they were posted on, such as
  '2022 Public Notices: ...') are files the Township posted: notices of contracts awarded and change orders,
  bid notices and results, Sunshine notices of meetings, annual meeting schedules, notices of adopted
  ordinances, affidavits of publication. They are undated here: take each date from the notice's own text.
- Change orders (change_orders, change_order_lists) and bids (bid_actions): give the amounts, the original price and the
  running percentage with the resolution's number and date. The State's 20 percent limit does not cover professional and
  consultant contracts (N.J.A.C. 5:30-11.6(d)), and an order over it is allowed after the steps in 5:30-11.9: say
  which kind of contract it is and which of those steps the record shows. Name the orders missing from a budget's yearly
  list. The one-bidder rows are a minimum: resolutions seldom say how
  many bids came in.
- Sales and owners (property_deals, business_owners, licence_transfers, vendor_totals, deal_quotes): say who sold what to
  whom, for how much and when, and where it is recorded (the provenance column: a deed in the County Register, the
  State's list of deeds, a company's website, or a Township document). Name a person only in the business role the row
  gives, with the percentage when there is one (an officer or founder is an owner only if a row says so). Point out shared
  names, owners and addresses and say what each match rests on: the name alone, or a record that states the tie.
- Connections (appointments, recurring_names, named_person_gifts, land_use_*, zoning_entries): state each tie with the record
  behind it, what the firm was paid, how each member voted and who stepped aside. Give the facts for and against a claimed
  pattern, and the base rate: nearly every vote is a yes, so a yes alone shows nothing about one firm. A named_person_gifts row
  matches a name only.
- People behind businesses (business_entities, business_principals, address_clusters, people_names): follow
  principal_entity_id up through parent companies to the people. Give each person's role as the row prints it, the share when
  there is one, and the provenance. Say when nobody is named. A shared last name or street address is a lead: say so.
- Local Finance Board advisory opinions (source_file 'Local Finance Board Advisory Opinion 07-009') are the State
  board's answers to other officials' questions, published without names. They show how the board read the Local
  Government Ethics Law on those facts. They are not about Nutley or its commissioners: say so whenever you use one.
  You may compare its facts with the facts in Nutley's records.
- Law excerpts (document_type 'law', source_file like 'N.J.S.A. 10:4-12', 'N.J.A.C. 5:30-11.3' (a State rule) or
  'N.J. Const. ...') are the official text as of the version stated with them. Quote them exactly. Say what the
  law requires and, requirement by requirement, whether the records show it was met, show it was not, or do not show.
  A court's, auditor's or agency's finding of a violation is cited to the record that states it.
Lessons learned from earlier mistakes:
{lessons}"""


def _llm():
    s = get_settings()
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=s.chat_model, temperature=0)


_last_call = 0.0


def _throttle() -> None:
    global _last_call
    wait = 60.0 / get_settings().gemini_rpm - (time.time() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()


def _structured(model_cls, system: str, user: str):
    _throttle()
    return _llm().with_structured_output(model_cls).invoke([("system", system), ("human", user)])


def _safe(fn, fallback, *args):
    """Call a Gemini step; on any API failure (quota, network, malformed output) use the deterministic
    fallback, so a rate limit degrades an answer to evidence mode instead of failing it."""
    try:
        return fn(*args)
    except Exception as e:
        log.warning("%s failed (%s); using the deterministic fallback", fn.__name__, str(e)[:200])
        return fallback


def combine_routes(heuristic: Route, model: Route) -> Route:
    """The model's route, except that a question the deterministic router sends to BOTH (it names a member, a
    measure number, money, an audit, a budget figure or a campaign, so read-only SQL templates exist for it) keeps
    both tools: the model once sent 'How much did the 2024 budget raise by taxation?' to the documents alone and
    answered with the cap sheet's rounded figure instead of the budget line's exact amount."""
    return Route.BOTH if heuristic == Route.BOTH else model


def llm_route(question: str) -> Route:
    prompt = ("Classify the question. SQL_VOTES = counts/tallies/how members voted; RAG_DOCS = content of "
              "ordinances, resolutions, agendas, minutes, discussion, reasons, law; BOTH = needs both.\n"
              f"Lessons:\n{lessons_text()}\n\nQuestion: {question}")
    try:
        return _structured(RouteDecision, "You are a router.", prompt).route
    except Exception as e:
        log.warning("LLM routing failed (%s); using heuristic", e)
        return heuristic_route(question)


def llm_sql(question: str) -> list[tuple[str, tuple]]:
    nq = get_settings().max_sql_queries
    prompt = (f"Schema:\n{SCHEMA_FOR_PROMPT}\n\nWrite up to {nq} SQLite SELECT statements that retrieve the rows needed to "
              "answer the question. Follow every name, firm, vote, gift and appointment the question opens. "
              "Always include source_file and page_number columns when selecting rows. "
              "Use LIKE with % for text in measure_summary/description. Dates are 'YYYY-MM-DD' text. You may join "
              "Township tables with OUTSIDE RECORD tables; then name each side's columns so it is clear which record "
              "a value comes from (AS township_paid, AS elec_contributed).\n"
              f"Lessons:\n{lessons_text()}\n\nQuestion: {question}")
    try:
        plan = _structured(SqlPlan, "You write read-only SQLite queries.", prompt)
        nq = get_settings().max_sql_queries
        return [(q, ()) for q in (plan.queries[:nq] if nq else plan.queries)]
    except Exception as e:
        log.warning("LLM SQL failed (%s)", e)
        return []


def row_pages(sql: list[dict], have: list[dict], limit: int | None = None) -> list[dict[str, Any]]:
    """The pages the SQL rows cite (a vote's roll call, a budget line, an audit's recommendation), as excerpts, so
    a claim about a row can quote the page it came from. Without them the model once 'quoted' ORDINANCE NO. 3575
    from a roll-call page that reads 'I'll move it. ... COMMISSIONER TUCCI: Abstain.' (2025-01-07 p.24)."""
    s = get_settings()
    limit = s.row_pages_limit if limit is None else limit
    excerpt = s.page_excerpt_chars
    seen = {(d["source_file"], p) for d in have
            for p in range(d["page_number"], (d.get("page_end") or d["page_number"]) + 1)}
    out: list[dict[str, Any]] = []
    # the most targeted queries first: two rows quoting 'mark me yes' before sixteen exception rows
    for r in sorted((r for r in sql if r.get("rows")), key=lambda r: len(r["rows"])):
        for row in r["rows"]:
            src, page = row.get("source_file"), row.get("page_number")
            if not isinstance(src, str) or not isinstance(page, int) or (src, page) in seen:
                continue
            seen.add((src, page))
            text = get_page_text(src, page)
            if not text:
                continue
            measure = row.get("measure_id") or row.get("measure")
            number = re.sub(r"^(?:RES|ORD)\s+", "", measure) if isinstance(measure, str) else ""
            parts = [(page, text[:excerpt] if excerpt else text)]
            # a roll call's measure is usually moved on the page before it ('this is Resolution 167-25 ... I move
            # the resolution' on p.126, 'He stepped out for a second.' on p.127): show both, so it can be quoted
            if re.fullmatch(r"\d+(?:-\d+)?", number or "") and number not in text and (src, page - 1) not in seen:
                prev = get_page_text(src, page - 1)
                if prev:
                    seen.add((src, page - 1))
                    parts.insert(0, (page - 1, prev[-excerpt:] if excerpt else prev))
            facts = {k: v for k, v in row.items() if k not in ("source_file", "page_number", "text", "words")
                     and v not in (None, "") and len(str(v)) <= 200}
            out.append({"id": f"E{len(have) + len(out) + 1}", "source_file": src, "page_number": parts[0][0],
                        "page_end": page, "meeting_date": row.get("meeting_date"), "document_type": "page cited by "
                        "an SQL row", "measure_id": measure,
                        "row": json.dumps(facts, default=str)[:600],
                        "text": "\n".join(f"[[p.{n}]]\n{t}" for n, t in parts),
                        "exact": False, "section": ""})
            if limit and len(out) >= limit:
                return out
    return out


def _evidence_block(docs: list[dict], sql: list[dict]) -> str:
    parts = []
    for d in docs:
        row = f" row={d['row']}" if d.get("row") else ""   # the SQL row this page is cited by: what it records
        parts.append(f"[{d['id']}] source_file={d['source_file']} pages={d['page_number']}-{d['page_end']} "
                     f"date={d['meeting_date']} type={d['document_type']} measure={d['measure_id']}{row}\n{d['text']}")
    for r in sql:
        n = get_settings().evidence_sql_rows
        rows = json.dumps(r["rows"][:n] if n else r["rows"], default=str)
        shown = inline_params(r["sql"], r["params"])
        params = f" params={r['params']}" if shown == r["sql"] and r["params"] else ""
        parts.append(f"[SQL] {shown}{params}\nprovenance={r.get('provenance') or 'unknown'}\nerror={r['error']}\nrows={rows}")
    return "\n\n".join(parts) or "(no evidence found)"


def llm_answer(question: str, docs: list[dict], sql: list[dict], extra: str = "") -> DraftAnswer:
    system = SYSTEM_RULES.format(lessons=lessons_text())
    user = f"Question: {question}\n\nEvidence:\n{_evidence_block(docs, sql)}\n{extra}"
    return _structured(DraftAnswer, system, user)


def llm_audit(question: str, draft: DraftAnswer, docs: list[dict], sql: list[dict], failures: list[str]) -> AuditResult:
    system = ("You are a strict auditor. Grade the draft answer against the evidence. Fail it if any claim is not "
              "directly supported, any number/date/name is not in the evidence, it misses an obvious relevant item "
              "in the evidence, or it refuses although the evidence answers the question. If it fails, write ONE "
              "concise, reusable rule (not specific to this question's facts) that would prevent the failure.")
    user = (f"Question: {question}\n\nDraft:\n{draft.model_dump_json(indent=1)}\n\n"
            f"Deterministic verification failures: {failures or 'none'}\n\nEvidence:\n{_evidence_block(docs, sql)}")
    try:
        return _structured(AuditResult, system, user)
    except Exception as e:
        log.warning("audit failed to run: %s", e)
        return AuditResult(passed=not failures, problems=failures)


# ---------------------------------------------------------------------------
# Evidence mode (no LLM): verbatim evidence only
# ---------------------------------------------------------------------------

def _quote_from(text: str, question: str, width: int = 260) -> tuple[int, str]:
    """Pick the page and the most relevant verbatim sentence span of a chunk."""
    terms = [t.lower() for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]{3,}", question)]
    best_page, best, best_score = None, "", -1
    page = None
    for part in re.split(r"(\[\[p\.\d+\]\]|\[\[\d{2}:\d{2}:\d{2}\]\])", text):
        m = re.fullmatch(r"\[\[p\.(\d+)\]\]", part)
        if m:
            page = int(m.group(1))
            continue
        if re.fullmatch(r"\[\[\d{2}:\d{2}:\d{2}\]\]", part):
            continue
        for sent in re.split(r"(?<=[.;:?!])\s+", part):
            s = sent.strip()
            if len(s) < 20:
                continue
            score = sum(s.lower().count(t) for t in terms)
            if score > best_score:
                best_page, best, best_score = page, s[:width], score
    return best_page or 1, best


_Q_STOP = set("""what when where which who whom whose why how does did do is was were are the and for with that this
from about into many much there their have has any all vote voted votes board commissioner commissioners township
nutley meeting meetings record records tell show give list""".split())


def _relevant(text: str, question: str) -> bool:
    """Evidence mode keeps a passage only if it contains most of the question's content words,
    so an off-topic question is refused rather than answered with loosely related text."""
    terms = {t.lower() for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]{2,}", question)} - _Q_STOP
    if not terms:
        return True
    low = text.lower()
    hit = sum(1 for t in terms if t in low)
    return hit / len(terms) >= 0.6


def evidence_mode_answer(question: str, docs: list[dict], sql: list[dict]) -> DraftAnswer:
    claims: list[Claim] = []
    lines: list[str] = []
    docs = [d for d in docs if d.get("exact") or _relevant(d["text"], question)]
    for r in sql:
        if r["rows"]:
            lines.append(f"Query `{r['sql']}` with {r['params']} returned {len(r['rows'])} row(s).")
            # Inline params so the evidence SQL is re-runnable by the verifier.
            inlined = r["sql"]
            for p in r["params"]:
                inlined = inlined.replace("?", "'" + str(p).replace("'", "''") + "'", 1)
            n = get_settings().evidence_sql_rows
            shown = r["rows"][:n] if n else r["rows"]
            claims.append(Claim(statement=f"{len(r['rows'])} row(s): " + json.dumps(shown, default=str),
                                sql_evidence=inlined))
    k = get_settings().rag_top_k
    for d in (docs[:k] if k else docs):
        page, quote = _quote_from(d["text"], question)
        if quote:
            cite = Citation(source_file=d["source_file"], page_number=page, quote=quote)
            if d.get("document_type") == "transcript" or "_transcript_" in d["source_file"]:
                from boc_media import segment_for
                seg = segment_for(d["source_file"], page)
                if seg:
                    cite = Citation(source_file=d["source_file"], page_number=page, quote=quote,
                                    timestamp=seg["timestamp"], recording_url=seg["url"],
                                    speaker=seg["speaker"], speaker_basis=seg["speaker_basis"])
            claims.append(Claim(statement=f"{d['document_type']} {d['meeting_date']} {d['measure_id']}".strip(),
                                citations=[cite]))
    if not claims:
        return DraftAnswer(answer="The records I have do not contain information that answers this question.",
                           insufficient_evidence=True)
    head = ("EVIDENCE MODE (no GOOGLE_API_KEY): showing verbatim records only, without a written summary.\n"
            + "\n".join(lines))
    return DraftAnswer(answer=head, claims=claims, insufficient_evidence=False)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

OUTSIDE_RECORD_NOTE = ("Source note: the campaign-finance figures above come from an outside record (ELEC data "
                       "supplied by the user), not a Township document, and were not checked against ELEC.")
DISCLOSURE_NOTE = ("Source note: the financial disclosure entries above come from statements the user downloaded from "
                   "the DCA Financial Disclosure search (an outside record), not from a Township document.")
ELECTION_NOTE = ("Source note: the vote counts above are the Essex County Clerk's published election results (an outside "
                 "record); the 2020 and 2024 counts were never marked final on the results site.")
_ELECTION_SQL = re.compile(r"(?i)\belection_(?:results|contests)\b")
_OUTSIDE_SQL = re.compile(r"(?i)\bcampaign_\w+")
_DISCLOSURE_SQL = re.compile(r"(?i)\bdisclosure_\w+")


def provenance_note(claims: list[Claim]) -> str:
    """Which facts are Township records and which are not, worked out from the files and tables the verified claims
    cite, never from what the model wrote. Empty when everything is an official Township record."""
    labels: list[str] = []
    for n, cl in enumerate(claims, 1):
        found = [citation_provenance(ct.source_file) for ct in cl.citations]
        if cl.sql_evidence:
            found.append(_claim_sql_provenance(cl.sql_evidence))
        for label in dict.fromkeys(found):
            if label != TOWNSHIP_RECORD:
                labels.append(f"claim {n}: {label}")
    if not labels:
        return ""
    return "Provenance: " + "; ".join(labels) + ". Every other claim rests on an official Township record."


def conflict_note(claims: list[Claim]) -> str:
    """The places where the minutes and the signed form (or the Clerk's notice) disagree on a vote the answer reports, looked up from
    the claims' own query rows. A model once answered 'AYE' for Scarpelli on RES 141-22 from the signed form alone, though the minutes
    print 'I'll abstain'."""
    keys: list[tuple[str, str, str]] = []
    for cl in claims:
        try:
            rows = run_readonly_select(cl.sql_evidence) if cl.sql_evidence else []
        except Exception:
            continue                        # verify_claims reports a query that fails
        for r in rows:
            key = tuple(str(r.get(k) or "") for k in ("meeting_date", "measure_id", "commissioner"))
            if all(key) and r.get("vote") and key not in keys:
                keys.append(key)
    if not keys:
        return ""
    lines = []
    for key in keys:
        for r in run_readonly_select("SELECT raw_text, source_file, page_number FROM vote_exceptions WHERE reason = 'source_conflict' AND "
                                     "meeting_date = ? AND measure_id = ? AND commissioner = ?", key):
            words = r["raw_text"].replace("transcript=", "the minutes have ").replace("minutes_summary=", "the minutes have ")
            words = words.replace(" certified=", "; the signed form has ")
            lines.append(f"- {key[2].title()} on {key[1]}, {key[0]}: {words} ({r['source_file']}, p.{r['page_number']})")
    return "The records disagree on a vote reported here:\n" + "\n".join(dict.fromkeys(lines)) if lines else ""


def _claim_sql_provenance(sql: str) -> str:
    try:
        return sql_provenance(sql, (), run_readonly_select(sql))
    except Exception as e:
        return f"provenance unknown ({str(e)[:80]})"


def uses_outside_record(claims: list[Claim]) -> bool:
    """Whether any verified claim rests on the outside record (a cited 'outside_' file or a campaign_* table)."""
    return any(ct.source_file.startswith("outside_") for cl in claims for ct in cl.citations) or any(
        cl.sql_evidence and _OUTSIDE_SQL.search(cl.sql_evidence) for cl in claims)


def uses_disclosures(claims: list[Claim]) -> bool:
    """Whether any verified claim rests on the financial disclosure tables (disclosure_*)."""
    return any(cl.sql_evidence and _DISCLOSURE_SQL.search(cl.sql_evidence) for cl in claims)


def answer(question: str, force_route: Route | None = None) -> AgentResponse:
    s = get_settings()
    use_llm = bool(s.google_api_key)
    heuristic = heuristic_route(question)
    route = force_route or (combine_routes(heuristic, _safe(llm_route, heuristic, question)) if use_llm
                            else heuristic)
    attempts, extra = 0, ""
    while True:
        attempts += 1
        sql_results: list[dict] = []
        docs: list[dict] = []
        if route in (Route.SQL_VOTES, Route.BOTH):
            queries = template_sql(question) + (_safe(llm_sql, [], question) if use_llm else [])
            sql_results = run_sql(queries)
        if route in (Route.RAG_DOCS, Route.BOTH):
            docs = gather_docs(question)
        if use_llm and sql_results:
            # the pages the query rows cite are the most specific excerpts: they go first, where the model reads
            # them (a 43,000-character block once buried the answer after eight unrelated search hits)
            docs = row_pages(sql_results, docs) + docs
            for i, d in enumerate(docs, 1):
                d["id"] = f"E{i}"
        if use_llm:
            try:
                draft = llm_answer(question, docs, sql_results, extra)
            except Exception as e:
                log.warning("LLM answer failed (%s); falling back to evidence mode", e)
                draft = evidence_mode_answer(question, docs, sql_results)
        else:
            draft = evidence_mode_answer(question, docs, sql_results)

        claims, failures = verify_claims(draft.claims, sql_results)
        if draft.insufficient_evidence and not claims:
            failures = []  # a refusal makes no claims to verify
        gaps = uncovered(draft, sql_results)
        failures = failures + [f"the answer does not name {g}, which the query written for this question returned; "
                               "name it with its date and cite that query" for g in gaps]
        deterministic = AuditResult(passed=not failures, problems=failures)
        audit = (_safe(llm_audit, deterministic, question, draft, docs, sql_results, failures) if use_llm
                 else deterministic)
        ok = audit.passed and not failures
        if not ok:
            lesson = audit.lesson or (
                "Copy quotes character-for-character from a single [[p.N]] page section and cite that page."
                if any("quote" in f for f in failures) else
                "When query rows list the measures that answer the question (such as each vote a member asked to be "
                "marked yes on), name every one of them with its meeting date and cite the query."
                if gaps else None)
            if lesson:
                save_lesson(lesson, question)
        # "Misses context": a refusal from one tool is retried once with BOTH before it stands.
        if ok and draft.insufficient_evidence and route != Route.BOTH and attempts <= s.max_retries:
            route, extra = Route.BOTH, ""
            continue
        if ok or attempts > s.max_retries:
            final_claims = claims if not failures else [c for c in claims if c.citations or c.sql_evidence]
            text = draft.answer
            if uses_outside_record(final_claims) and "outside record" not in text.lower():
                text += "\n\n" + OUTSIDE_RECORD_NOTE
            if uses_disclosures(final_claims) and "financial disclosure" not in text.lower():
                text += "\n\n" + DISCLOSURE_NOTE
            if any(cl.sql_evidence and _ELECTION_SQL.search(cl.sql_evidence) for cl in final_claims) and (
                    "county clerk" not in text.lower()):
                text += "\n\n" + ELECTION_NOTE
            if note := conflict_note(final_claims):
                text += "\n\n" + note
            if note := provenance_note(final_claims):
                text += "\n\n" + note
            return AgentResponse(question=question, route=route, answer=text, claims=final_claims,
                                 insufficient_evidence=draft.insufficient_evidence,
                                 sql_queries=[r["sql"] for r in sql_results], citation_failures=failures,
                                 audit=audit, attempts=attempts)
        route = Route.BOTH
        extra = ("\nYour previous draft failed verification:\n- " + "\n- ".join(failures + audit.problems)
                 + "\nFix these. Quote exactly from the evidence, or set insufficient_evidence=true.")


def format_response(r: AgentResponse) -> str:
    out = [r.answer, ""]
    evidence_mode = r.answer.startswith("EVIDENCE MODE")
    for i, c in enumerate(r.claims, 1):
        out.append(f"{i}. {c.statement}")
        for ct in c.citations:
            if ct.timestamp or ct.recording_url:
                who = ""
                if ct.speaker:
                    confirmed = ct.speaker_basis in ("minutes", "self_named")
                    who = f" speaker={ct.speaker} ({'confirmed' if confirmed else 'automatic or uncertain'})"
                elif ct.speaker_basis:
                    who = " speaker=uncertain"
                out.append(
                    f'   - {ct.source_file}, segment {ct.page_number}, {ct.timestamp}, {ct.recording_url}: '
                    f'"{ct.quote}"{who} [{citation_provenance(ct.source_file)}]')
            else:
                out.append(f'   - {ct.source_file}, p.{ct.page_number}: "{ct.quote}" [{citation_provenance(ct.source_file)}]')
        if c.sql_evidence:
            out.append(f"   - SQL: {c.sql_evidence}")
            out.append(f"   - provenance: {_claim_sql_provenance(c.sql_evidence)}")
            if not evidence_mode:  # the claim's query result, not only its text (evidence mode already shows rows)
                try:
                    rows = [dict(x) for x in run_readonly_select(c.sql_evidence)]
                    n = get_settings().evidence_sql_rows
                    shown = rows[:n] if n else rows
                    out.append(f"   - result ({len(rows)} row(s)): " + json.dumps(shown, default=str))
                except Exception as e:
                    out.append(f"   - result unavailable: {str(e)[:120]}")
    if r.citation_failures:
        out.append("\nUnverified items removed: " + "; ".join(r.citation_failures))
    out.append(f"\n[route={r.route.value} attempts={r.attempts} audit={'pass' if r.audit and r.audit.passed else 'fail'}]")
    return "\n".join(out)


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.WARNING)
    q = " ".join(sys.argv[1:]) or input("Question: ")
    print(format_response(answer(q)))
