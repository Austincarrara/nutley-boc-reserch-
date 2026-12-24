"""Write the Nutley Board of Commissioners knowledge report, built only from the database.

Every line of the report is one of: a count from SQLite, a row with the file and page it came from,
or a verbatim quote from a stored page or statute. Headings and short labels are the only words the
generator adds, so the report cannot say more than the record does. Where the record is silent (a
meeting with no minutes online, a vote grid posted blank), the report says so instead of filling it in.

    python report_boc.py                      # reports/boc_knowledge_report.md + reports/*.csv
    python report_boc.py --after 2026-11-05   # the "changes since" section starts after this date

The CSV files hold the full lists (every meeting, ordinance, contract, closed session, split vote);
the Markdown report shows the totals and the most useful rows of each.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import difflib
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Sequence

from boc_planning import PB_MEMBERS
from boc_db import readonly_conn
from boc_members import TERMS, roster_on
from boc_models import NOT_BOARD_SQL, OTHER_BODY_SQL, PageText
from boc_payments import corrections
from boc_votes import ordinance_adopted_date

OUT_DIR = Path(__file__).with_name("reports")
MEMBER_ORDER = ("ORECHIO", "COCCHIOLA", "TUCCI", "EVANS", "SCARPELLI", "PETRACCO", "ROGERS", "KELLY")


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def cell(v: object, limit: int = 0) -> str:
    s = "" if v is None else re.sub(r"\s+", " ", str(v)).strip()
    if limit and len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s.replace("|", "\\|")


def cite(src: str | None, page: int | None) -> str:
    return f"`{src}` p.{page}" if src else ""


def table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    rows = list(rows)
    if not rows:
        return "_none in the record_\n"
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def write_csv(name: str, headers: Sequence[str], rows: Iterable[Sequence[object]]) -> Path:
    path = OUT_DIR / name
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    return path


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


# leaves out pages of a transcript that are another meeting's transcript again (boc_dedupe.find_repeated_pages)
OWN_PAGE = ("NOT EXISTS (SELECT 1 FROM repeated_pages r WHERE r.source_file = p.source_file AND "
            "r.page_number = p.page_number)")


def copies(conn: sqlite3.Connection) -> set[str]:
    try:
        return {r[0] for r in conn.execute("SELECT source_file FROM document_copies")}
    except sqlite3.OperationalError:
        return set()


_ORD_ID = re.compile(r"^(?:(HEARING|AMEND|READING) )?ORD (\d{3,5})$")
_TITLES: dict[str, str] = {}


def ord_titles(conn: sqlite3.Connection) -> dict[str, str]:
    if not _TITLES:
        for no, title in conn.execute("SELECT ord_no, title FROM ordinance_headers WHERE title != '' "
                                      "ORDER BY file_kind = 'adopt' DESC"):
            _TITLES.setdefault(no, flat(title))
    return _TITLES


def label(conn: sqlite3.Connection, measure: str, summary: str) -> str:
    """What a roll call was on: an ordinance's printed title where the record has it, else the ledger summary."""
    m = _ORD_ID.match(measure or "")
    title = ord_titles(conn).get(m.group(2), "") if m else ""
    if not title:
        return summary
    step = {"HEARING": "Hearing on: ", "AMEND": "Amendment to: ", "READING": "Reading of: "}.get(m.group(1) or "", "")
    return step + title


def term_window(key: str, person: str) -> tuple[str | None, str | None]:
    for t in TERMS:
        if t.key == key and t.person == person:
            return (t.start.isoformat() if t.start else None, t.end.isoformat() if t.end else None)
    return None, None


def in_window(col: str, start: str | None, end: str | None) -> tuple[str, list[str]]:
    sql, args = [], []
    if start:
        sql.append(f"{col} >= ?")
        args.append(start)
    if end:
        sql.append(f"{col} < ?")
        args.append(end)
    return (" AND ".join(sql) or "1"), args


# ---------------------------------------------------------------------------
# sections
# ---------------------------------------------------------------------------

def coverage(conn: sqlite3.Connection, today: str) -> str:
    cp = copies(conn)
    out = ["## 1. What the database holds\n"]
    rows = conn.execute(
        "SELECT document_type, source_file, page_count, ocr_pages, meeting_date FROM processed_files "
        "WHERE document_type != 'law'").fetchall()
    agg: dict[str, list] = defaultdict(lambda: [0, 0, 0, "9999", "0000", 0])
    for dtype, src, pages, ocr, md in rows:
        a = agg[dtype]
        if src in cp:
            a[5] += 1
            continue
        a[0] += 1
        a[1] += pages or 0
        a[2] += ocr or 0
        if md:
            a[3], a[4] = min(a[3], md), max(a[4], md)
    out.append(table(["Document type", "Files", "Pages", "Pages read by OCR", "First", "Last",
                      "Re-posted copies (counted once)"],
                     [(k, *v[:3], *(("", "") if v[3] == "9999" else v[3:5]), v[5]) for k, v in sorted(agg.items())]))
    meetings = meeting_rows(conn, today)
    held = [m for m in meetings if not m["cancelled"] and m["date"] <= today]
    out.append(f"\nMeeting dates listed by the Township (portal and archive): **{len(meetings)}**; "
               f"cancelled: **{sum(m['cancelled'] for m in meetings)}**; held up to {today}: **{len(held)}**; "
               f"held with minutes online: **{sum(bool(m['minutes']) for m in held)}**; "
               f"held with no minutes online: **{sum(not m['minutes'] for m in held)}** (section 9).\n")
    by_year: dict[str, Counter] = defaultdict(Counter)
    for m in meetings:
        y = by_year[m["date"][:4]]
        y["listed"] += 1
        if m["cancelled"]:
            y["cancelled"] += 1
            continue
        if m["date"] > today:
            y["upcoming"] += 1
            continue
        y["held"] += 1
        y["minutes"] += bool(m["minutes"])
        y["agenda"] += bool(m["agenda"])
        y["votes"] += m["votes"] > 0
        y["media"] += bool(m["media"])
    out.append(table(["Year", "Listed", "Cancelled", "Held", "Minutes online", "Agenda online",
                      "Votes recorded", "Audio/video link", "Upcoming"],
                     [(y, c["listed"], c["cancelled"], c["held"], c["minutes"], c["agenda"], c["votes"],
                       c["media"], c["upcoming"]) for y, c in sorted(by_year.items())]))
    total = conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0]
    rc = conn.execute("SELECT COUNT(*) FROM (SELECT 1 FROM votes GROUP BY source_file, meeting_date, measure_id,"
                      " roll_call_seq)").fetchone()[0]
    out.append(f"\nRecorded votes (one row per member per roll call): **{total:,}** in **{rc:,}** roll calls.\n")
    out.append(table(["How the vote was read", "Rows", "First", "Last"], conn.execute(
        "SELECT vote_basis, COUNT(*), MIN(meeting_date), MAX(meeting_date) FROM votes GROUP BY 1 ORDER BY 2 DESC")))
    out.append("\n`certified_grid` = the clerk's signed Record of Vote form; `transcript` = the court reporter's "
               "verbatim roll call; `minutes_summary` = the clerk's typed minutes; `legal_notice` = the roll call printed in "
               "the Clerk's published notice of an ordinance's adoption, used only where no other record of that vote is "
               "online. When a transcript and the signed form disagree, the vote entered is the signed form's; when two "
               "copies of a form disagree, neither is entered. Both kinds of difference are listed in section 8.5.\n")
    out.append(table(["Unresolved item (not entered as a vote)", "Source", "Count"], conn.execute(
        "SELECT reason, basis, COUNT(*) FROM vote_exceptions WHERE reason <> 'clerk_note' GROUP BY 1, 2 ORDER BY 3 DESC")))
    notes = conn.execute("SELECT COUNT(*), COUNT(DISTINCT source_file) FROM vote_exceptions WHERE reason = 'clerk_note'").fetchone()
    if notes[0]:
        out.append(f"\nBeside **{notes[0]:,}** marks on the signed forms the clerk also typed a note, such as \"Via Phone\", \"Exited "
                   "at 7:50 PM\" or \"Abstained\". The note is kept with the vote (`vote_exceptions`, reason `clerk_note`).\n")
    law = conn.execute("SELECT SUM(corpus IN ('NJSA', 'NJCONST')), COUNT(DISTINCT CASE WHEN corpus = 'NJSA' THEN title_no END), "
                       "SUM(corpus = 'NJAC'), SUM(corpus = 'LFB') FROM law_sections").fetchone()
    ver = conn.execute("SELECT group_concat(version, '; ') FROM law_sources WHERE bundle IN ('STATUTES', 'NJCONST')").fetchone()[0]
    cites = conn.execute("SELECT COUNT(*) FROM law_citations WHERE source_file NOT IN (SELECT source_file FROM "
                         f"processed_files WHERE document_type IN {NOT_BOARD_SQL})").fetchone()[0]
    media = conn.execute("SELECT COUNT(*), MIN(meeting_date), MAX(meeting_date) FROM media_links").fetchone()
    out.append(f"\nNew Jersey statutes stored: **{law[0]:,}** sections, the State Constitution's included, from **{law[1]}** "
               f"titles ({cell(ver)}); State rules for municipalities (N.J.A.C.): **{law[2] or 0:,}** sections; Local Finance "
               f"Board ethics opinions: **{law[3] or 0:,}**. "
               f"Statute citations found in Board documents: **{cites:,}**. Audio/video links: **{media[0]}** "
               f"({media[1]} to {media[2]}).\n")
    return "\n".join(out)


def meeting_rows(conn: sqlite3.Connection, today: str) -> list[dict]:
    cp = copies(conn)
    docs: dict[str, set[str]] = defaultdict(set)
    for src, md, dtype in conn.execute("SELECT source_file, meeting_date, document_type FROM processed_files "
                                       f"WHERE meeting_date IS NOT NULL AND document_type NOT IN {OTHER_BODY_SQL}"):
        if src not in cp:
            docs[md].add(dtype)
    votes = dict(conn.execute("SELECT meeting_date, COUNT(*) FROM votes GROUP BY 1"))
    media = {r[0] for r in conn.execute("SELECT DISTINCT meeting_date FROM media_links")}
    out = []
    for md, titles, cancelled in conn.execute(
            "SELECT meeting_date, group_concat(DISTINCT title), MIN(cancelled) FROM meetings "
            "GROUP BY meeting_date ORDER BY meeting_date"):
        d = docs.get(md, set())
        out.append({"date": md, "title": titles or "", "cancelled": bool(cancelled), "minutes": "minutes" in d,
                    "agenda": "agenda" in d, "resolution": "resolution" in d, "ordinance": "ordinance" in d,
                    "votes": votes.get(md, 0), "media": md in media, "docs": sorted(d)})
    return out


_MONTH_ALT = "January|February|March|April|May|June|July|August|September|October|November|December"
_MIN_HEAD = re.compile(r"(?m)^[ \t]*(?:[IVX]+\.|\d+\.)?[ \t]*MINUTES[ \t]*:?[ \t]*(?:\(\d+\))?[ \t]*$")
_MIN_STOP = re.compile(r"^(?:[A-Z][A-Z/&,' ]{2,}[A-Z]\s*(?:\(\d+\))?\s*:|(?:EXECUTIVE\s+(?:SESSION\s+)?MINUTES|COMMUNICATIONS?|"
                       r"CORRESPONDENCE|PROCLAMATIONS?|REPORTS?|BILLS|ORDINANCES?|RESOLUTIONS?|PUBLIC\s+(?:COMMENT|HEARING)|"
                       r"PRESENTATIONS?|ADJOURN\w*)\b|None\b)")
_MIN_SKIP = re.compile(r"^(?:\d{1,2}|EP/RMC\S*|Page\s+\d+.*|Agenda\b.*|\W*)$", re.I)
_MIN_DATE = re.compile(r"(?P<m>" + _MONTH_ALT + r")\s+(?P<d>\d{1,2})\s*,?\s*(?P<y>\d{4})")
_OTHER_BODY = re.compile(r"(?i)water\s+supply|planning\s+board|zoning|board\s+of\s+education|library|shade\s+tree|county")


def minutes_listed(text: str) -> list[tuple[dt.date, str, str, str]]:
    """The minutes an agenda lists for approval under its MINUTES heading: (meeting date, the agenda's note on it,
    the date as printed, the agenda's line). Two-column lists ('June 2, 2008 September 4, 2008(Comm. Scarpelli Absent/Excused)',
    2009-06-09) give both dates; a date inside a note ('... Absent/Excused at the October 2, 2012 meeting') is not a
    listing; another body's minutes (the Water Supply Commission's, 2008-2009) are left out."""
    m = _MIN_HEAD.search(text)
    if not m:
        return []
    body = text[m.end():]
    # a date broken over two lines ('... & March 4,\n2014'; 'March\n19, 2013', 2014-04-15)
    body = re.sub(r"\b((?:" + _MONTH_ALT + r")\s+\d{1,2},?)[ \t]*\n[ \t]*(\d{4})\b", r"\1 \2", body)
    body = re.sub(r"\b(" + _MONTH_ALT + r")[ \t]*\n[ \t]*(\d{1,2},?\s*\d{4})\b", r"\1 \2", body)
    out: list[tuple[dt.date, str, str, str]] = []
    idle = 0
    group = ""                 # 'Regular Meetings:', 'Executive Session "2012":' (2014-04-15): holds for the lines after it
    for line in body.splitlines():
        s = line.strip()
        if _MIN_SKIP.match(s):
            continue
        s = re.sub(r"^(?:[\u2022\u27a2\u2756\uf076\uf07e\uf0b7\uf0a7*-]+|[a-z]\.|\(\d+\))\s*", "", s)
        if _MIN_STOP.match(s):
            break
        found = [d for d in _MIN_DATE.finditer(s) if not re.search(r"(?i)(?:\b(?:at|of|on)\s+the|@)\s*$", s[:d.start()])]
        if _OTHER_BODY.search(s) or not found:
            idle += 1                      # a note carried onto its own line; three in a row end the list
            if idle >= 3:
                break
            continue
        idle = 0
        g = re.match(r"^([A-Za-z][A-Za-z\"\u201c\u201d' ]{2,40}?\d{0,4}[\"\u201d]?)\s*:", s)
        if g and g.end() <= found[0].start():
            group = g.group(1).strip()
        clean = [re.sub(r"^(?:[\s/,&(.;-]|and\b)+|(?:[\s/,&).;-]|\band)+$", "",
                        s[d.end(): found[i + 1].start() if i + 1 < len(found) else len(s)]) for i, d in enumerate(found)]
        lead = [""] * len(found)
        for i in range(len(found) - 1):
            # 'September 4, 2012 & Continued Meeting September 10, 2012', 'November 7, 2024 (continued on November
            # 8, 2024)': the words between the dates describe the second
            # ('July 16, 2008 (Continued Meeting) October 21, 2008' is a note on the first, closed by its bracket)
            between = s[found[i].end(): found[i + 1].start()].strip()
            if (re.fullmatch(r"(?i)continu\w*(?:\s+meeting)?(?:\s+(?:of|on|held\s+on))?", clean[i])
                    and not between.endswith(")")):
                lead[i + 1], clean[i] = clean[i], ""
        for i, d in enumerate(found):
            try:
                day = dt.datetime.strptime(f"{d['m']} {d['d']} {d['y']}", "%B %d %Y").date()
            except ValueError:
                continue
            note = "; ".join(x for x in (lead[i], clean[i]) if x)
            if group and not re.search(r"(?i)regular", group):
                note = f"{group}; {note}" if note else group
            if day not in [o[0] for o in out]:
                out.append((day, note, d.group(0), s))
    return out


def continued_inside(conn: sqlite3.Connection, day: dt.date) -> str | None:
    """A minutes file of the 60 days before that records a continued sitting on this day ('Meeting Minutes
    September 10, 2012, 9:00 AM, continued meeting of September 4, 2012', 2012-09-04 minutes p.24; 'Meeting Minutes
    Tuesday, June 1, 2010, 7:00 P.M. & Continued Meeting Of Friday, June 4, 2010', 2010-06-01 minutes p.1)."""
    printed = re.compile(rf"(?i)\b{day.strftime('%B')}\s+{day.day}(?:st|nd|rd|th)?,?\s+{day.year}\b")
    for src, pg, text in conn.execute(
            "SELECT p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f USING (source_file) "
            "WHERE f.document_type = 'minutes' AND f.meeting_date BETWEEN ? AND ? ORDER BY f.meeting_date, 1, 2",
            ((day - dt.timedelta(days=60)).isoformat(), day.isoformat())):
        for m in printed.finditer(text):
            if re.search(r"(?i)continu|reconven|adjourned\s+meeting", text[max(0, m.start() - 80): m.end() + 80]):
                return f"{src} p.{pg}"
    return None


def listed_minutes(conn: sqlite3.Connection) -> list[dict]:
    """Every set of minutes the Board's agendas list for approval, with whether those minutes are online: in their
    own file, or as a sitting inside another meeting's minutes (a continued meeting's votes dated to that sitting)."""
    cp = copies(conn)
    pages: dict[tuple[str, str], list[tuple[int, str]]] = defaultdict(list)
    for src, md, pg, text in conn.execute(
            "SELECT p.source_file, f.meeting_date, p.page_number, p.text FROM pages p JOIN processed_files f "
            "USING (source_file) WHERE f.document_type = 'agenda' AND p.page_number <= 4 ORDER BY 1, 3"):
        if src not in cp and md:
            pages[(src, md)].append((pg, text))
    own = {r[0] for r in conn.execute("SELECT DISTINCT meeting_date FROM processed_files WHERE document_type = 'minutes'")}
    inside = dict(conn.execute(
        "SELECT v.meeting_date, MIN(v.source_file) FROM votes v JOIN processed_files f USING (source_file) "
        "WHERE f.document_type = 'minutes' GROUP BY 1"))
    calendar = {r[0] for r in conn.execute("SELECT meeting_date FROM meetings WHERE cancelled = 0")}
    first = conn.execute("SELECT MIN(meeting_date) FROM processed_files WHERE document_type != 'law'").fetchone()[0]
    out: list[dict] = []
    for (src, md), pp in sorted(pages.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        for day, note, printed, line in minutes_listed("\n".join(t for _, t in pp)):
            k = day.isoformat()
            page = next((pg for pg, t in pp if printed in t), pp[0][0])
            if k >= md:
                status = "date as printed is not before the agenda's own date"
            elif re.search(r"(?i)executive", note):
                status = "executive session (not posted)"
            elif first and k < first:
                status = "before the online record"
            elif k in own:
                status = "online"
            elif k in inside:
                status = f"online inside {inside[k]}"
            elif (held := continued_inside(conn, day)):
                status = f"online inside {held}"
            else:
                status = "not online"
            out.append({"minutes_of": k, "note": note, "line": line, "agenda_date": md, "agenda_file": src,
                        "page": page, "on_calendar": k in calendar, "status": status})
    return out


def members(conn: sqlite3.Connection) -> str:
    out = ["## 2. The commissioners, one by one\n",
           "Terms and offices come from the quoted pages. Vote counts are rows in the ledger inside the "
           "member's term; `ABSENT` means recorded absent for that roll call. A member's first and last vote "
           "are the first and last roll calls in the online record, not necessarily the first and last of "
           "their service (records online start in 2008).\n"]
    persons = sorted({(t.key, t.person) for t in TERMS}, key=lambda kp: (
        MEMBER_ORDER.index(kp[0]) if kp[0] in MEMBER_ORDER else 99,
        term_window(*kp)[0] or "0000"))
    for key, person in persons:
        start, end = term_window(key, person)
        out.append(f"### {person} (`{key}`)\n")
        out.append(f"- On the Board: {'before the online records (2008)' if not start else start} to "
                   f"{'present (latest record)' if not end else end}")
        for src, page, quote in conn.execute(
                "SELECT DISTINCT source_file, page_number, quote FROM member_terms WHERE member_key = ? AND person = ?",
                (key, person)):
            out.append(f"  - \"{cell(quote, 220)}\" ({cite(src, page)})")
        said = conn.execute("SELECT said_on, speaker, quote, source_file, page_number FROM member_history "
                            "WHERE member_key = ? AND person = ? ORDER BY said_on", (key, person)).fetchall()
        if said:
            out.append("- Service before the online records begin, as said on the record (the earlier records "
                       "themselves are not online):")
            out += [f"  - {d}, {sp}: \"{cell(q, 220)}\" ({cite(src, pg)})" for d, sp, q, src, pg in said]
        offices = conn.execute(
            "SELECT office, start_date, end_date, source_file, page_number, quote, note FROM member_offices "
            "WHERE member_key = ? AND person = ? ORDER BY start_date, office", (key, person)).fetchall()
        if offices:
            out.append("- Offices:")
            for office, s, e, src, page, quote, note in offices:
                out.append(f"  - **{office}**, {s} to {e or 'present'}: \"{cell(quote, 200)}\" ({cite(src, page)})"
                           + (f". Note: {cell(note)}" if note else ""))
        if _has(conn, "election_results"):
            ran = conn.execute(
                "SELECT r.election_date, r.place, (SELECT COUNT(*) FROM election_results x WHERE x.election_date = "
                "r.election_date AND x.contest = r.contest), r.votes, r.percent, r.seated_after, c.status "
                "FROM election_results r JOIN election_contests c USING (election_date, contest) WHERE r.member_key = ? "
                "AND upper(r.candidate) LIKE ? ORDER BY r.election_date",
                (key, person.split()[0].upper() + "%")).fetchall()
            if ran:
                out.append("- Commissioner elections (Essex County Clerk results, an outside record; on the Board "
                           "afterwards per the Board's own records):")
                out += [f"  - {d}: {v:,} votes ({pct}%), place {pl} of {n} candidates; "
                        f"{'on the Board afterwards' if seated else 'not on the Board afterwards'}"
                        + ("" if st.startswith("Essex County Clerk") else f" [{st}]")
                        for d, pl, n, v, pct, seated, st in ran]
        roster = audit_roster(conn, key, person)
        if roster:
            out.append("- As the Township's annual audits list them (schedule \"Officials in Office and Surety "
                       "Bonds\", verbatim):")
            out += [f"  - {y} audit: {cell(t, 160)} ({cite(src, pg)})" for y, t, src, pg in roster]
        where, args = in_window("meeting_date", start, end)
        tot = conn.execute(
            f"SELECT SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT'), MIN(meeting_date),"
            f" MAX(meeting_date), COUNT(DISTINCT meeting_date) FROM votes WHERE commissioner = ? AND {where}",
            [key, *args]).fetchone()
        if tot and tot[4]:
            out.append(f"- Recorded votes: AYE **{tot[0]}**, NAY **{tot[1]}**, ABSTAIN **{tot[2]}**, ABSENT "
                       f"**{tot[3]}** on **{tot[6]}** meeting dates, {tot[4]} to {tot[5]}.")
        else:
            out.append("- Recorded votes: none in the online record.")
        nays = conn.execute(
            f"SELECT meeting_date, measure_id, measure_summary, vote_basis, source_file, page_number FROM votes "
            f"WHERE commissioner = ? AND vote = 'NAY' AND {where} ORDER BY meeting_date", [key, *args]).fetchall()
        if nays:
            out.append("- Every NAY vote:")
            for d, m, s, b, src, p in nays:
                words = vote_words(conn, key, d, m, src, p, b, only_why=True)
                out.append(f"  - {d} {m}: {cell(label(conn, m, s), 140)} [{b}] ({cite(src, p)})"
                           + (f" — {words}" if words else "") + conflict_note(conn, key, d, m))
        abst = conn.execute(
            f"SELECT meeting_date, measure_id, measure_summary, vote_basis, source_file, page_number FROM votes "
            f"WHERE commissioner = ? AND vote = 'ABSTAIN' AND {where} ORDER BY meeting_date", [key, *args]).fetchall()
        if abst:
            out.append(f"- Every ABSTAIN vote ({len(abst)}), with the words the record has for it:")
            for d, m, s, b, src, p in abst:
                words = vote_words(conn, key, d, m, src, p, b)
                out.append(f"  - {d} {m}: {cell(label(conn, m, s), 110)} [{b}] ({cite(src, p)})"
                           + (f" — {words}" if words else "") + conflict_note(conn, key, d, m))
        out.append("")
    out.append(elections_table(conn))
    return "\n".join(out)


def elections_table(conn: sqlite3.Connection) -> str:
    """Every candidate in Nutley's commissioner elections that the Essex County Clerk publishes (2008-2024)."""
    if not _has(conn, "election_results"):
        return ""
    out = ["### Commissioner elections, 2008-2024 (Essex County Clerk results, an outside record)\n",
           "Five commissioners are elected at large every four years in May. Counts are as the Clerk's results pages "
           "(2008, 2012, 2016) and the results site the Clerk links to (2020, 2024) print them; the last two were "
           "never marked final there. 'On the Board afterwards' is read from the Board's own records, not from the "
           "ranking. Earlier elections are not on the Clerk's site.\n"]
    rows = []
    contests = conn.execute("SELECT election_date, election, reporting, total, status, source_url, last_updated FROM "
                            "election_contests ORDER BY election_date").fetchall()
    for d, title, rep, total, status, url, upd in contests:
        out.append(f"- **{d}** {title}: {rep} reporting, {total:,} votes cast for commissioner (each voter may "
                   f"choose up to five); {status}; last updated {upd}; {url}")
        for pl, cand, votes, pct, key, seated, quote in conn.execute(
                "SELECT place, candidate, votes, percent, member_key, seated_after, quote FROM election_results "
                "WHERE election_date = ? ORDER BY place, candidate", (d,)):
            rows.append((d, pl, cand, f"{votes:,}", pct, key or "",
                         {1: "yes", 0: "no"}.get(seated, "not a Board member in the records"), quote))
    out.append("")
    out.append(table(["Election", "Place", "Candidate (as printed)", "Votes", "%", "Member", "On the Board afterwards",
                      "Line as printed"], rows))
    write_csv("election_results.csv", ["election_date", "place", "candidate", "votes", "percent", "member_key",
                                       "on_board_afterwards", "line_as_printed"], rows)
    return "\n".join(out) + "\n"


# 'I'm going to abstain as Mr. ... is a relative of mine. He's an objector.' (2011-10-04 p.39): a private person's name is
# left out; the page has it
_RELATIVE = re.compile(r"\b(?:Mr|Mrs|Ms|Dr)\.?\s+[A-Z][\w'-]+(?=\s+is\s+a\s+(?:relative|cousin|friend))")


def vote_words(conn, key, day, measure, src="", page=0, basis="", limit: int = 260, only_why: bool = False) -> str:
    """What the record prints at a member's abstention or vote against (table ``vote_words``): words that give a reason
    first, then somebody telling the member to abstain, else the answer itself."""
    if not _has(conn, "vote_words"):
        return ""
    rows = conn.execute(
        "SELECT kind, speaker, words, reason, source_file, page_number FROM vote_words WHERE meeting_date = ? AND measure_id = ? "
        "AND commissioner = ? ORDER BY reason DESC, kind = 'said to the member' DESC, kind = 'answer' DESC, page_number",
        (day, measure, key)).fetchall()
    keep = [r for r in rows if r[3] or r[0] == "said to the member"] or ([] if only_why else rows[:1])
    out = []
    for kind, speaker, words, _, s, p in keep[:3]:
        who = {"said to the member": f"{speaker.title()} to the member: ", "said before": "earlier at the meeting: ",
               "minutes": "the minutes: ", "form": "typed on the form: "}.get(kind, "")
        out.append(f"{who}\"{cell(_RELATIVE.sub('[a private individual]', words), limit)}\" ({cite(s, p)})")
    return "; ".join(out)


def _has(conn: sqlite3.Connection, table: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone() is not None


def audit_roster(conn: sqlite3.Connection, key: str, person: str) -> list[tuple[int, str, str, int]]:
    """(year, title, file, page) for one commissioner from the audits' Officials in Office schedules. Two people
    share the key SCARPELLI, so the first name has to appear in the schedule's name as well."""
    if not _has(conn, "audit_officials"):
        return []
    first = person.split()[0].strip(".,").lower()
    return [(y, t, src, pg) for y, n, t, src, pg in conn.execute(
        "SELECT audit_year, name, title, source_file, page_number FROM audit_officials WHERE member_key = ? "
        "ORDER BY audit_year, line_no", (key,)) if first in n.lower()]


def audit_offices(conn: sqlite3.Connection) -> str:
    if not _has(conn, "audit_officials"):
        return ""
    rows = conn.execute("SELECT audit_year, name, title, source_file, page_number FROM audit_officials "
                        "WHERE member_key IS NOT NULL ORDER BY audit_year, line_no").fetchall()
    if not rows:
        return ""
    years = sorted({r[0] for r in rows})
    out = [f"\n### 3.1 The same offices as the Township's annual audits record them ({years[0]}–{years[-1]})\n",
           "Each annual audit has a schedule, \"Officials in Office and Surety Bonds\", naming the commissioners "
           "with their titles and the dates of any change during the year. It is the auditor's record, not the "
           "Board's, and it covers years whose minutes are not online. Titles are verbatim, so scanned audits "
           "keep their OCR errors (for example \"05/08112\" for 05/08/12). Where a schedule dates a change it can "
           "differ from the Board's records above: the 2012 schedule dates the change of Mayor to 05/08/12, the day "
           "of the election, while the Board reorganized on 2012-05-15; the 2011 schedule ends Mayor Cocchiola's "
           "term on 12/30/11, the 2012 schedule and the minutes on 01/31/12. Years in which a schedule leaves out an "
           "office-holder are listed in section 8.6.\n"]
    out.append(table(["Audit year", "Name", "Title (verbatim)", "Source"],
                     [(y, n, cell(t, 140), cite(src, pg)) for y, n, t, src, pg in rows]))
    officers = conn.execute(
        "SELECT audit_year, name, title, source_file, page_number FROM audit_officials WHERE member_key IS NULL AND "
        "(title LIKE '%Clerk%' AND title NOT LIKE '%Court%' AND title NOT LIKE '%Health%' AND title NOT LIKE '%Senior%' "
        "OR title LIKE '%Chief Financial%' OR title LIKE '%Attorney%' OR title LIKE '%Magistrate%' "
        "OR title LIKE '%Administrator%' AND title NOT LIKE '%Court%') ORDER BY audit_year, line_no").fetchall()
    if officers:
        write_csv("audit_officers.csv", ["audit_year", "name", "title", "source_file", "page_number"], officers)
        out.append("\nThe Township's appointed officers in the same schedules (clerk, chief financial officer, "
                   "attorney, magistrate, administrator; full list in `audit_officers.csv`):\n")
        out.append(table(["Audit year", "Name", "Title (verbatim)", "Source"],
                         [(y, n, cell(t, 120), cite(src, pg)) for y, n, t, src, pg in officers]))
    return "\n".join(out)


def audits_section(conn: sqlite3.Connection) -> str:
    if not _has(conn, "audit_recommendations"):
        return ""
    recs = conn.execute("SELECT audit_year, item, text, source_file, page_number FROM audit_recommendations "
                        "ORDER BY audit_year, CAST(item AS INTEGER)").fetchall()
    caps = conn.execute("SELECT audit_year, text, source_file, page_number FROM audit_corrective_action "
                        "ORDER BY audit_year").fetchall()
    audited = [r[0] for r in conn.execute(
        "SELECT CAST(substr(title, 1, 4) AS INTEGER) FROM processed_files WHERE document_type = 'financial' "
        "AND title GLOB '[12][0-9][0-9][0-9] Audit' ORDER BY 1")]
    if not audited:
        return ""
    found = {r[0] for r in recs}
    out = ["\n### 6.9 The Township's annual audits: what the auditor recommended\n",
           f"Audits on the Township's \"Budget and Financial Documents\" page: **{len(audited)}** "
           f"({audited[0]}–{audited[-1]}). Each ends with a \"Summary of Recommendations\"; below is every item, "
           "verbatim, with the page. \"NONE\" means the auditor listed no recommendation that year. A "
           "recommendation is the auditor's finding about the Township's books and procedures.\n"]
    rows = [(y, i or "–", cell(t, 400), cite(src, pg)) for y, i, t, src, pg in recs]
    missing = [y for y in audited if y not in found]
    # The auditor heads each item with the area it concerns ("Water Rents:", "Municipal Court:"); the same
    # heading in several audits is the same weakness reported again.
    topics: dict[str, list[int]] = {}
    shown: dict[str, str] = {}
    for y, i, t, src, pg in recs:
        m = re.match(r"\s*([A-Z][A-Za-z ,&/'()-]{2,60}?)\s*(?::|(?=\s+a\.\s))", t)
        if m:
            heading = re.sub(r"\s+", " ", m.group(1)).strip()
            shown.setdefault(heading.lower(), heading)
            topics.setdefault(heading.lower(), []).append(y)
    repeat = sorted(((shown[k], sorted(set(v))) for k, v in topics.items() if len(set(v)) > 1),
                    key=lambda kv: (-len(kv[1]), kv[0]))
    if repeat:
        out.append("Areas the auditor raised in more than one year (the heading the auditor gave the item):\n")
        out.append(table(["Area (auditor's heading)", "Audits that list it", "Years"],
                         [(k, len(v), ", ".join(map(str, v))) for k, v in repeat]) + "\n")
    out.append(table(["Audit year", "Item", "Recommendation (verbatim)", "Source"], rows))
    if missing:
        out.append(f"\nNo Summary of Recommendations could be read from the {', '.join(map(str, missing))} "
                   "audit(s) (scanned pages or a different layout); the full text is still searchable.")
    if caps:
        out.append("\nWhat became of the prior year's recommendations (\"Corrective Action Plan\", verbatim):\n")
        out.append(table(["Audit year", "Corrective action plan", "Source"],
                         [(y, cell(t, 420), cite(src, pg)) for y, t, src, pg in caps]))
    write_csv("audit_recommendations.csv", ["audit_year", "item", "text", "source_file", "page_number"], recs)
    return "\n".join(out)


# Private individuals named in lawsuits and settlements are masked in this derived report (the cited
# file has the full text); organisations keep their names.
_ORG_WORDS = re.compile(r"(?i)\b(LLC|L\.L\.C|Inc|Corp|Corporation|Company|Co\.|Association|Local|Board|Township|"
                        r"Department|NJDEP|Authority|Foundation|P\.C|LLP|Esqs?|Roche|Prism)\b")
_PERSON_SLOTS = (
    re.compile(r"(Plaintiff,?\s+)([A-Z][a-z]+(?:\s+[A-Z]\.)?\s+[A-Z][A-Za-z'-]+)"),
    re.compile(r"((?:agreement|matter)\s+with\s+)([A-Z][a-z]+\s+[A-Z][A-Za-z'-]+)(?=\s*/)"),
    re.compile(r"((?:in the matter(?: of)?|in reference to|pertaining to|regarding|concerning)\s+)"
               r"([A-Z][a-z]+(?:\s+[A-Z][A-Za-z'-]+)?)(?=\s+vs?\.?\s)"),
    re.compile(r"(/\s*)([A-Z][a-z]+(?:\s+[A-Z][A-Za-z'-]+)?)(?=\s+vs?\.?\s)"),
    # 'in the following matter, Malik Saqib vs. ...' (Dec 15, 2026 agenda: 'vs' with no full stop)
    re.compile(r"((?:[Mm]atter|[Cc]ase|[Aa]ction)(?:\s+of)?,?\s+)([A-Z][a-z]+(?:\s+[A-Z]\.)?\s+[A-Z][A-Za-z'-]+)"
               r"(?=\s+vs?\.?\s)"),
)


def mask_people(text: str) -> str:
    """Replace a private individual's name in a lawsuit or settlement caption with [private individual]."""
    def sub(m: re.Match) -> str:
        return m.group(1) + (m.group(2) if _ORG_WORDS.search(m.group(2)) else "[private individual]")
    for rx in _PERSON_SLOTS:
        text = rx.sub(sub, text)
    return text


_SETTLE = re.compile(r"settle", re.I)
_OPIOID = re.compile(r"opioids?\s+settlement", re.I)
_LAWSUIT = re.compile(r"(?i)litigation|docket")
_TAX_JUDGMENT = re.compile(r"(?i)(tax\s+court|judge?ments?)")
_REFUND = re.compile(r"(?i)refund|overpayment")
_LAST_AMOUNT = re.compile(r"\$?\s?(\d{1,3}(?:,\d{3})*\.\d{2})\b")


def _last_amount(desc: str) -> float | None:
    found = _LAST_AMOUNT.findall(desc)
    return float(found[-1].replace(",", "")) if found else None


def _roll_call(conn: sqlite3.Connection, day: str, measure: str) -> str:
    """The fullest recorded roll call on a measure that day, as a tally."""
    r = conn.execute(
        "SELECT SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT'), COUNT(*), source_file, "
        "MIN(page_number) FROM votes WHERE meeting_date = ? AND measure_id = ? GROUP BY source_file, roll_call_seq "
        "ORDER BY COUNT(*) DESC, source_file LIMIT 1", (day, measure)).fetchone()
    if not r:
        return "no roll call online"
    parts = [f"{k} {n}" for k, n in zip(("AYE", "NAY", "ABSTAIN", "ABSENT"), r[:4]) if n]
    note = f"; only {r[4]} members recorded" if r[4] < 5 else ""
    return f"{', '.join(parts)}{note} ({cite(r[5], r[6])})"


def legal_section(conn: sqlite3.Connection) -> str:
    """6.10: settlements, lawsuits and tax-appeal refunds the Board approved by resolution."""
    cp = copies(conn)
    items: dict[tuple[str, str], tuple[str, str, int]] = {}
    for md, mid, desc, src, pg in conn.execute(
            "SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
            "WHERE measure_id IS NOT NULL ORDER BY meeting_date, source_file, page_number"):
        if src not in cp and (md, mid) not in items:
            items[(md, mid)] = (flat(desc), src, pg)
    settle, suits, opioid, refunds, nutclif = [], [], [], [], []
    for (md, mid), (desc, src, pg) in sorted(items.items()):
        if _OPIOID.search(desc):
            opioid.append((md, mid, _last_amount(desc), src, pg))
        elif _SETTLE.search(desc):
            settle.append((md, mid, desc, src, pg))
        elif _LAWSUIT.search(desc):
            suits.append((md, mid, desc, src, pg))
        elif _TAX_JUDGMENT.search(desc) and _REFUND.search(desc):
            refunds.append((md, mid, _last_amount(desc), desc, src, pg))
        if re.search(r"(?i)nutcliff?\b", desc):
            nutclif.append((md, mid, desc, src, pg))
    if not (settle or suits or refunds):
        return ""
    out = ["\n### 6.10 Settlements, lawsuits and tax-appeal refunds approved by resolution\n",
           "Taken from the agenda text of each resolution, with the fullest roll call recorded on it. Names of "
           "private individuals in lawsuit captions are shown as [private individual]; the cited page has the "
           "full text. Amounts are the figures printed on the agenda.\n",
           f"**Settlement agreements ({len(settle)}).** These include labour agreements reached by \"negotiated "
           "settlement\" and disputes over water bills.\n"]
    rows = [(md, mid, cell(mask_people(d), 230), _roll_call(conn, md, mid), cite(src, pg))
            for md, mid, d, src, pg in settle]
    out.append(table(["Date", "Measure", "Agenda text", "Roll call", "Source"], rows))
    srows = [(md, mid, cell(mask_people(d), 230), _roll_call(conn, md, mid), cite(src, pg))
             for md, mid, d, src, pg in suits]
    out.append(f"\n**Lawsuits and outside lawyers named in resolutions ({len(suits)}).** Contracts for outside "
               "litigation counsel and other items that name a docket or a lawsuit:\n")
    out.append(table(["Date", "Measure", "Agenda text", "Roll call", "Source"], srows))
    if nutclif:
        out.append("\n**PB Nutclif Master, LLC (the former Roche site).** A 2016 resolution names the Roche site "
                   "owner and its successors: \"Hoffmann-La Roche, Inc. (\"HLR\") is the fee owner of the Property "
                   "... including but not limited to PB Nutclif Med, LLC\" (`2016-08-02_resolution_Resolutions_"
                   "4d4f15.pdf` p.10). Every agenda item that names PB Nutclif, in order:\n")
        out.append(table(["Date", "Measure", "Agenda text", "Roll call", "Source"],
                         [(md, mid, cell(d, 230), _roll_call(conn, md, mid), cite(src, pg))
                          for md, mid, d, src, pg in nutclif]))
        if _has(conn, "payments"):
            paid = conn.execute(
                "SELECT meeting_date, po_number, amount, source_file, page_number FROM payments "
                "WHERE vendor LIKE '%NUTCLIF%' ORDER BY meeting_date, po_number").fetchall()
            if paid:
                out.append(f"\nBill-list payments to PB Nutclif Master LLC ({len(paid)}, "
                           f"${sum(r[2] for r in paid):,.2f} in all):\n")
                out.append(table(["Bill list", "P.O.", "Amount", "Source"],
                                 [(d, po, f"${a:,.2f}", cite(src, pg)) for d, po, a, src, pg in paid]))
                out.append("\nThe $587,203.81 on the 2020-06-16 list matches the tax-overpayment refund for 340 Kingsland "
                           "Street (the PB Nutclif site, RES 159-18 above) in RES 130-20: \"340 KINGSLAND STREET "
                           "$587,203.81/2020\" (`2020-06-04_resolution_Resolutions_5cc103.pdf` p.17).\n")
        out.append("\nWhat the 2025 settlement resolved, in the resolution's words: PB Nutclif appealed to the "
                   "Essex County Construction Board of Appeals \"alleging that certain invoices were improperly "
                   "charged against PB Nutclif's escrow accounts\"; the first appeal \"resulted in the Board "
                   "affirming PB Nutclif's appeal in the amount of $127,608.31\", a second appeal concerned "
                   "\"$52,418.81\", and the Township agreed to \"refund PB Nutclif $177,996.71\" "
                   "(`2025-06-17_resolution_BOC_Resolutions_-_6-17-25_679cd6.pdf` p.7). Escrow accounts pay the "
                   "Township's outside professionals for reviewing a developer's applications. The governing law, "
                   "N.J.S.A. 40:55D-53.2a(d): \"If a charge is disallowed after payment to a professional or "
                   "consultant who is not an employee of the municipality, the professional or consultant shall "
                   "reimburse the municipality in the amount of any such disallowed charge.\" No record online "
                   "says which professionals' invoices were disallowed or whether any reimbursed the Township.\n")
    if refunds:
        by_year: dict[str, list] = defaultdict(list)
        for r in refunds:
            by_year[r[0][:4]].append(r)
        def biggest(rs: list) -> str:
            top = max((r for r in rs if r[2] is not None), key=lambda r: r[2], default=None)
            return f"${top[2]:,.2f} ({top[1]}, {top[0]})" if top else ""
        out.append(f"\n**Property-tax refunds after successful tax appeals ({len(refunds)} resolutions).** Refunds "
                   "the Board authorized after a Tax Court or County Board of Taxation judgment, by year:\n")
        out.append(table(["Year", "Resolutions", "Sum of amounts printed", "Largest"],
                         [(y, len(rs), f"${sum(r[2] or 0 for r in rs):,.2f}", biggest(rs))
                          for y, rs in sorted(by_year.items())]))
        unpriced = sum(1 for r in refunds if r[2] is None)
        if unpriced:
            out.append(f"\n{unpriced} of these resolutions print no amount on the agenda.\n")
    if opioid:
        total = sum(a or 0 for _, _, a, _, _ in opioid)
        unpriced = [mid for _, mid, a, _, _ in opioid if a is None]
        out.append(f"\n**National opioid settlement money.** {len(opioid)} resolutions ({opioid[0][0][:4]}–"
                   f"{opioid[-1][0][:4]}) insert opioid-settlement grant revenue into the budget; amounts printed: "
                   f"${total:,.2f} in all"
                   + (f" ({', '.join(unpriced)} prints no amount)" if unpriced else "")
                   + ". This is money paid to the Township, not a settlement it made.\n")
    write_csv("settlements_and_lawsuits.csv", ["kind", "date", "measure", "agenda_text", "amount", "roll_call",
                                               "source_file", "page_number"],
              [("settlement", md, mid, mask_people(d), _last_amount(d), _roll_call(conn, md, mid), src, pg)
               for md, mid, d, src, pg in settle]
              + [("lawsuit", md, mid, mask_people(d), _last_amount(d), _roll_call(conn, md, mid), src, pg)
                 for md, mid, d, src, pg in suits]
              + [("tax_appeal_refund", md, mid, mask_people(d), a, _roll_call(conn, md, mid), src, pg)
                 for md, mid, a, d, src, pg in refunds]
              + [("opioid_settlement_revenue", md, mid, "", a, _roll_call(conn, md, mid), src, pg)
                 for md, mid, a, src, pg in opioid])
    return "\n".join(out)


_PRIOR_COLUMN = re.compile(r"07[-\s]?[1l]90\s+[\d,.]+\s+\$?\s*([1-9]\d{0,2}(?:,\d{3}){2,}(?:\.\d{2})?)")


def _prior_column(conn: sqlite3.Connection, src: str) -> tuple[str, int] | None:
    """The previous year's amount printed beside line 07-190 in a budget's revenue sheet (sheet 11)."""
    for pg, text in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number",
                                 (src,)):
        m = _PRIOR_COLUMN.search(re.sub(r"\s+", " ", text or ""))
        if m:
            return m.group(1), pg
    return None


def _ufb_notes(conn: sqlite3.Connection, final: dict[int, tuple], intro: dict[int, tuple]) -> list[str]:
    """Where a year's figure comes from its user-friendly budget, say so; where a user-friendly budget prints a
    different figure from the full budget of the same stage, give both."""
    import boc_finance
    agree, used, differ = [], [], []
    for y, stage, title, src in boc_finance.ufb_docs(conn):
        row = (final if stage == "adopted" else intro).get(y)
        if row is None:
            continue
        if row[3] == src:
            used.append((y, stage, title, row))
            continue
        pages = [(int(p), t or "") for p, t in conn.execute(
            "SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
        got = boc_finance.levy_from_ufb(pages)
        if got and abs(got[0] - row[2]) < 0.005:
            agree.append(f"{y} {stage}")
        elif got:
            differ.append(f"{y}: the {title}'s revenue summary prints ${got[0]:,.2f} for \"Local Tax for Municipal "
                          f"Purposes\" ({cite(src, got[1])}); the full {stage} budget prints ${row[2]:,.2f} "
                          f"({cite(row[3], row[4])}). The table uses the full budget.")
    out = [f"{y}: no full {stage} budget with a readable levy line is on file; the {stage} figure is read from the "
           f"{title}'s revenue summary ({cite(row[3], row[4])}), which prints the current year's amount twice, under "
           f"Total Anticipated Revenue and again in the General Budget column"
           + (f". Where both documents are on file the two agree ({', '.join(agree)})" if agree else "") + "."
           for y, stage, title, row in used]
    return out + differ


def levy_section(conn: sqlite3.Connection) -> str:
    """6.11: the amount raised by taxation for municipal purposes, from each year's budget documents."""
    if not _has(conn, "budget_levy"):
        return ""
    rows = conn.execute("SELECT budget_year, stage, amount, source_file, page_number, quote, reads FROM budget_levy "
                        "ORDER BY budget_year").fetchall()
    if not rows:
        return ""
    rank = {"adopted": 0, "certified": 1, "amended": 2}
    final: dict[int, tuple] = {}
    intro: dict[int, tuple] = {}
    for r in rows:
        if r[1] == "introduced":
            intro[r[0]] = r
        elif r[1] in rank and (r[0] not in final or rank[r[1]] < rank[final[r[0]][1]]):
            final[r[0]] = r
    years = range(min(r[0] for r in rows), max(r[0] for r in rows) + 1)
    out = ["\n### 6.11 The municipal tax levy, year by year\n",
           "The \"amount to be raised by taxation for municipal purposes\" (budget line 07-190) is the part of "
           "Nutley's property tax that the Board sets in its budget. It does not include the minimum library tax "
           "(line 07-192), which the budget lists separately, or the school and county taxes, which are not part of "
           "the municipal budget. N.J.S.A. 40A:4-45.45(a)(1): \"In the preparation of its budget the amount to be "
           "raised by taxation by a local unit shall not exceed ... the sum of new ratables, the adjusted tax levy, "
           "and the total of waivers approved\"; each budget's levy cap sheet shows that calculation, and the same "
           "section lists the exclusions.\n"]
    table_rows, prev = [], None
    notes = []
    for y in years:
        f, i = final.get(y), intro.get(y)
        if not f:
            nxt = final.get(y + 1)
            pc = _prior_column(conn, nxt[3]) if nxt else None
            if pc:
                notes.append(f"{y}: no adopted budget is online; the {y + 1} budget prints {y}'s amount as "
                             f"${pc[0]} beside line 07-190 ({cite(nxt[3], pc[1])}).")
            elif i:
                notes.append(f"{y}: no adopted budget is online; only the introduced budget.")
            else:
                notes.append(f"{y}: no budget for this year is online.")
            table_rows.append((y, "not online", f"${i[2]:,.2f}" if i else "", "", "", cite(i[3], i[4]) if i else "", "", ""))
            prev = None
            continue
        at_adoption = (f"{f[2] - i[2]:+,.2f}" if i and abs(f[2] - i[2]) >= 0.005 else ("no change" if i else ""))
        if at_adoption and i and i[6] == 1 and at_adoption != "no change":
            at_adoption += " (introduced figure read once)"
        yoy = f"{(f[2] / prev - 1):+.1%}" if prev else ""
        pc, nxt = None, None
        for cand in sorted((r for r in rows if r[0] == y + 1), key=lambda r: {**rank, "introduced": 3}.get(r[1], 4)):
            pc = _prior_column(conn, cand[3])
            if pc:
                nxt = cand
                break
        if pc:
            agrees = abs(float(pc[0].replace(",", "")) - f[2]) < 1.0
            check = (f"agrees (${pc[0]}, {y + 1} budget p.{pc[1]})" if agrees
                     else f"differs: ${pc[0]} ({cite(nxt[3], pc[1])})")
        else:
            check = ""
        table_rows.append((y, f"${f[2]:,.2f}", f"${i[2]:,.2f}" if i else "", at_adoption, yoy,
                           f"{cite(f[3], f[4])}: \"{cell(f[5], 120)}\"", f[6], check))
        prev = f[2]
    out.append(table(["Year", "Adopted levy (07-190)", "At introduction", "Changed at adoption",
                      "Change from previous year", "Source and quote", "Times read",
                      "Next year's budget prints for this year"], table_rows))
    notes += _ufb_notes(conn, final, intro)
    known = [final[y] for y in years if y in final]
    if len(known) > 1:
        a, b = known[0], known[-1]
        out.append(f"\nFrom {a[0]} to {b[0]} the adopted levy went from ${a[2]:,.2f} to ${b[2]:,.2f} "
                   f"({b[2] / a[2] - 1:+.1%}).")
    if notes:
        out.append("\n" + "\n".join(f"- {n}" for n in notes))
    if _has(conn, "budget_levy_cap"):
        cap: dict[int, dict[str, float]] = defaultdict(dict)
        capsrc: dict[int, tuple[str, int]] = {}
        for y, src, pg, item, amt in conn.execute("SELECT budget_year, source_file, page_number, item, amount "
                                                  "FROM budget_levy_cap ORDER BY budget_year"):
            cap[y][item] = amt
            capsrc[y] = (src, pg)
        if cap:
            def money(v: float | None) -> str:
                return "" if v is None else (f"(${-v:,.2f})" if v < 0 else f"${v:,.2f}")
            out.append("\n**The levy and the state levy cap.** From each budget's levy cap sheet: the 2% increase the "
                       "cap allows, the increases the law lets a town add above it (\"exclusions\"), unused room "
                       "carried from earlier years (the \"cap bank\"), and how far the adopted levy came in under the "
                       "maximum. N.J.S.A. 40A:4-45.45(a)(2): a local unit that has not been granted a waiver under "
                       "N.J.S.A. 40A:4-45.46 \"may add to its adjusted tax levy in any one "
                       "of the next three succeeding years, the amount of the difference between the maximum allowable "
                       "amount to be raised by taxation ... and the actual amount to be raised by taxation\". A blank "
                       "cell: not printed on that year's sheet. Sheets before "
                       f"{min(cap)} use another layout or are scans and were not read.\n")
            out.append(table(["Year", "2% increase", "Health insurance", "Pensions", "Debt service",
                              "Capital improvements", "Total exclusions", "Cap bank used", "Maximum allowed",
                              "Levy adopted", "Over (under) the cap", "Source"],
                             [(y, money(d.get("two_percent_increase")), money(d.get("health_insurance_exclusion")),
                               money(d.get("pension_exclusion")), money(d.get("debt_service_exclusion")),
                               money(d.get("capital_improvements_exclusion")), money(d.get("total_exclusions")),
                               money(d.get("cap_bank_applied")), money(d.get("maximum_allowable")),
                               money(final[y][2]) if y in final else "", money(d.get("over_under_cap")),
                               cite(*capsrc[y])) for y, d in sorted(cap.items())]))
            write_csv("levy_cap.csv", ["budget_year", "item", "amount", "source_file", "page_number"],
                      [(y, k, v, capsrc[y][0], capsrc[y][1]) for y, d in sorted(cap.items()) for k, v in d.items()])
    if _has(conn, "tax_levy_split"):
        split: dict[int, dict[str, tuple[float, str, int]]] = defaultdict(dict)
        for y, src, pg, item, amt in conn.execute("SELECT levy_year, source_file, page_number, item, amount "
                                                  "FROM tax_levy_split ORDER BY levy_year"):
            split[y][item] = (amt, src, pg)
        if split:
            def part(d: dict, k: str) -> str:
                return f"${d[k][0]:,.2f}" if k in d else ""
            def share(d: dict) -> str:
                if "total_levy" in d and "municipal_and_library" in d and d["total_levy"][0]:
                    return f"{d['municipal_and_library'][0] / d['total_levy'][0]:.1%}"
                return ""
            out.append("\n**The whole property tax the Township bills, and the Township's part of it.** From each "
                       "Annual Financial Statement: the total tax levy, the local school district tax, the county "
                       "taxes, and the Township's own amount (municipal purposes plus the minimum library tax). The "
                       "school and county amounts are set by those bodies, not by the Board of Commissioners. The "
                       "parts do not add exactly to the total, which also carries added and omitted taxes. "
                       "Statements that are scans, or whose lines could not be read, are left out.\n")
            out.append(table(["Year", "Total tax levy", "School district tax", "County taxes",
                              "Township (municipal + library)", "Township share", "Source"],
                             [(y, part(d, "total_levy"), part(d, "school_tax"), part(d, "county_tax"),
                               part(d, "municipal_and_library"), share(d),
                               f"`{next(iter(d.values()))[1]}` " + ", ".join(
                                   f"{k.replace('_', ' ')} p.{v[2]}" for k, v in d.items()))
                              for y, d in sorted(split.items())]))
            write_csv("tax_levy_split.csv", ["levy_year", "item", "amount", "source_file", "page_number"],
                      [(y, k, v[0], v[1], v[2]) for y, d in sorted(split.items()) for k, v in d.items()])
    once = [f"{r[0]} {r[1]}" for r in rows if r[6] == 1]
    if once:
        out.append(f"\nRead only once in its document (the scanned text is poor; check the cited page): "
                   f"{', '.join(once)}.")
    write_csv("tax_levy.csv", ["budget_year", "stage", "amount", "source_file", "page_number", "quote", "reads"], rows)
    return "\n".join(out)


# ---- 6.12 Bill-list payments made out to members by name ----

_NICKNAMES = {"THOMAS": ("TOM",), "STEVEN": ("STEVE",), "JOSEPH": ("JOE",), "ALPHONSE": ("AL",)}
_DEPARTMENTS = (("public_affairs", "Public Affairs"), ("revenue_finance", "Revenue and Finance"),
                ("public_safety", "Public Safety"), ("public_works", "Public Works"),
                ("parks_property", "Parks and Public Property"), ("water_sewer_utility", "Water and Sewer Utility"))
_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# Medicare's standard monthly Part B premium (CMS fact sheets: 2022-2023 https://www.cms.gov/newsroom/fact-sheets/
# 2023-medicare-parts-b-premiums-and-deductibles-2023-medicare-part-d-income-related-monthly ; 2024-2025
# https://www.cms.gov/newsroom/fact-sheets/2025-medicare-parts-b-premiums-and-deductibles ; 2026
# https://www.cms.gov/newsroom/fact-sheets/2026-medicare-parts-b-premiums-deductibles)
PART_B_STANDARD = {2022: 170.10, 2023: 164.90, 2024: 174.70, 2025: 185.00, 2026: 202.90}
_PART_B_SOURCES = ("https://www.cms.gov/newsroom/fact-sheets/2023-medicare-parts-b-premiums-and-deductibles-2023-"
                   "medicare-part-d-income-related-monthly", "https://www.cms.gov/newsroom/fact-sheets/2025-medicare-"
                   "parts-b-premiums-and-deductibles", "https://www.cms.gov/newsroom/fact-sheets/2026-medicare-parts-b-"
                   "premiums-deductibles")
_BUSINESS_WORD = re.compile(r"\b(?:INC|LLC|L\.L\.C|LLP|CO|CORP|COMPANY|SERVICES?|SUPPLY|GROUP|ASSOC\w*|BANK|NJ|STATE|"
                            r"TOWNSHIP|COUNTY|DEPT|DEPARTMENT|NJSHBP\S*|TRUST|FUND|BOARD|UNIVERSITY|AUTHORITY)\b", re.I)


def _plain_name(s: str) -> str:
    return " ".join(re.sub(r"[^A-Z ]", " ", (s or "").upper()).split())


def member_name_forms(person: str) -> set[str]:
    """How a bill list may print a member's name: 'Mauro G. Tucci' -> MAURO TUCCI, MAURO G TUCCI; 'Thomas J. Evans'
    also TOM EVANS; 'John V. Kelly, III' also JOHN KELLY III. A title or another suffix ('DR. JOSEPH SCARPELLI',
    'STEVEN ROGERS, II') is another name."""
    base, _, suffix = person.partition(",")
    parts = _plain_name(base).split()
    first, last, middle = parts[0], parts[-1], parts[1:-1]
    out = set()
    for f in (first, *_NICKNAMES.get(first, ())):
        for mid in ([], middle):
            for suf in ([], _plain_name(suffix).split()):
                out.add(" ".join([f, *mid, last, *suf]))
    return out


def page_quote(conn: sqlite3.Connection, src: str, page: int, start: str, end: str) -> str | None:
    """The page's own words from ``start`` through ``end`` (spacing collapsed), or None when either is not there."""
    row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (src, page)).fetchone()
    t = flat(row[0]) if row else ""
    i = t.find(start)
    j = t.find(end, i) if i >= 0 else -1
    return t[i:j + len(end)] if i >= 0 and j >= 0 else None


def _run_after_benefits(conn: sqlite3.Connection, src: str, po: str) -> tuple[int, str, float, str] | None:
    """When the line is one of an unbroken run of payees printed as people's names that follows a State Health
    Benefits Program line on the same list (P.O. order): (run length, that line's payee, amount, P.O.)."""
    lines = conn.execute("SELECT po_number, vendor, amount FROM payments WHERE source_file = ? AND po_number IS NOT NULL "
                         "ORDER BY po_number", (src,)).fetchall()
    for k, (p, v, a) in enumerate(lines):
        if not (v or "").upper().startswith("NJSHBP"):
            continue
        run = []
        for p2, v2, _ in lines[k + 1:]:
            if _BUSINESS_WORD.search(v2 or "") or len((v2 or "").split()) < 2:
                break
            run.append(p2)
        if po in run:
            return len(run), v, a, p
    return None


def member_payments_section(conn: sqlite3.Connection) -> str:
    """6.12: bill-list lines made out to a current or former commissioner by name, and what the record says such
    payments are."""
    out = ["\n### 6.12 Bill-list payments made out to Board members by name\n",
           "The bill lists print a payee and an amount, never what a payment is for. These are the lines whose payee is "
           "printed as the name of a current or former commissioner (first and last name, with or without the middle "
           "initial). The lists give no address, so a payee of the same name may be another person: these are name "
           "matches. Every line, with its P.O. number, file and page, is in `reports/member_payments.csv`.\n"]
    if not _has(conn, "payments"):
        return "\n".join(out + ["No bill lists have been ingested yet.\n"])
    forms: dict[str, tuple[str, str]] = {}
    for t in TERMS:
        for f in member_name_forms(t.person):
            forms.setdefault(f, (t.key, t.person))
    cols = ", ".join(c for c, _ in _DEPARTMENTS)
    found = []
    for row in conn.execute(f"SELECT meeting_date, po_number, vendor, amount, {cols}, source_file, page_number "
                            "FROM payments ORDER BY meeting_date, page_number, line_no"):
        who = forms.get(_plain_name(row[2]))
        if who:
            dept = [name for (c, name), v in zip(_DEPARTMENTS, row[4:10]) if v]
            found.append((who, row[0], row[1], row[2], row[3], "; ".join(dept), row[10], row[11]))
    write_csv("member_payments.csv", ["member", "meeting_date", "po_number", "payee_as_printed", "amount",
                                      "department_column", "source_file", "page"],
              [(w[1], *r) for w, *r in found])
    groups: dict[tuple[str, str], list] = {}
    for w, *r in found:
        groups.setdefault((w[1], r[2]), []).append(r)
    rows = []
    for (person, payee), rs in sorted(groups.items(), key=lambda kv: -sum(x[3] for x in kv[1])):
        months = Counter(_MONTH_ABBR[int(r[0][5:7]) - 1] for r in rs)
        rows.append((person, payee, len(rs), f"{sum(r[3] for r in rs):,.2f}", rs[0][0], rs[-1][0],
                     "; ".join(sorted({r[4] for r in rs})), ", ".join(f"{m} ×{n}" for m, n in months.most_common())))
    out.append(table(["Member (name match)", "Payee as printed", "Lines", "Total ($)", "First list", "Last list",
                      "Department column", "Months"], rows))

    # what the record says such payments are
    said = []
    code = conn.execute("SELECT source_file FROM processed_files WHERE source_file LIKE '%Ord_3496_Adopt%' "
                        "ORDER BY source_file LIMIT 1").fetchone()
    if code:
        q = page_quote(conn, code[0], 10, "§ 127-32 Medicare premium reimbursement.", "payable to the employee.")
        if q:
            said.append(f"The Township Code, Chapter 127 as re-adopted by Ordinance 3496 (adopted 2022-09-06): \"{q}\" "
                        f"({cite(code[0], 10)})")
        q = page_quote(conn, code[0], 10, "C. This provision shall apply to elected municipal officials",
                       "[Added 1-16-2001 by Ord. No. 2660]")
        if q:
            said.append(f"The same Code's Article VIII, 'Health Benefits for Retired Employees', § 127-31: \"{q}\" "
                        f"({cite(code[0], 10)})")
    for day, start, end, intro in (
            ("2021-12-07", "MAYOR TUCCI: Yeah. I believe it's a Medicare reimbursement",
             "different levels of reimbursement.",
             "On 2021-12-07 a resident asked Mayor Tucci what a payment of about $6,500 to him on that night's list was "
             "for (P.O. 21-03258, $6,550.80)"),
            ("2009-07-07", "Mr. Moore asked Commissioner Tucci why there were two items on the bill list payable to "
             "Mr. Scarpelli", "health insurance for two months.",
             "On 2009-07-07 (typed minutes)")):
        for (src,) in conn.execute("SELECT source_file FROM processed_files WHERE meeting_date = ? AND document_type = "
                                   "'minutes' AND source_file NOT IN (SELECT source_file FROM document_copies)", (day,)):
            for (pg,) in conn.execute("SELECT page_number FROM pages WHERE source_file = ? ORDER BY page_number", (src,)):
                q = page_quote(conn, src, pg, start, end)
                if q:
                    q = mask_people(q.replace("Mr. Moore", "[a resident]"))
                    more = ""
                    if day == "2021-12-07":
                        m = page_quote(conn, src, pg + 1, "It goes by your income", "is in fact submitted.")
                        more = f" and, on the next page, \"{m}\" ({cite(src, pg + 1)})" if m else ""
                    said.append(f"{intro}: \"{q}\" ({cite(src, pg)}){more}")
                    break
    if said:
        out.append("What the Township's own records say such payments are:\n")
        out += [f"- {x}" for x in said]
        out.append("")

    # the amounts against Medicare's standard Part B premium
    checks = []
    for (person, payee), rs in groups.items():
        hits = Counter()
        for r in rs:
            y = int(r[0][:4])
            std = PART_B_STANDARD.get(y)
            if std and abs(r[3] - 6 * std) < 0.005:
                hits["6"] += 1
            elif std and abs(r[3] - 12 * std) < 0.005:
                hits["12"] += 1
        n_years = sum(1 for r in rs if int(r[0][:4]) in PART_B_STANDARD)
        if hits:
            parts = ([f"{hits['6']} equal six months of that year's standard premium"] if hits["6"] else []) + (
                [f"{hits['12']} equal twelve months of it (six months for two people)"] if hits["12"] else [])
            checks.append(f"{person} ('{payee}'): of {n_years} lines from {min(PART_B_STANDARD)} to "
                          f"{max(PART_B_STANDARD)}, " + " and ".join(parts))
    if checks:
        out.append("Set beside Medicare's standard monthly Part B premium (CMS: "
                   + ", ".join(f"${v:,.2f} in {y}" for y, v in PART_B_STANDARD.items())
                   + "; " + ", ".join(f"[{i + 1}]({u})" for i, u in enumerate(_PART_B_SOURCES)) + "):\n")
        out += [f"- {c}." for c in checks]
        out.append("\nAmounts above the standard premium fit what Mayor Tucci said on 2021-12-07, that the "
                   "reimbursement goes by income; the online record holds neither the premium notices he said are "
                   "submitted nor the purchase orders, so how each amount was worked out is not shown.\n")
    # lines in a run of named people after a health-benefits payment
    runs = []
    for w, *r in found:
        hit = _run_after_benefits(conn, r[5], r[1])
        if hit:
            runs.append(f"{r[0]}: '{r[2]}' ${r[3]:,.2f} ({r[4]}, P.O. {r[1]}) is one of {hit[0]} lines to payees "
                        f"printed as people's names that follow '{hit[1]}' (${hit[2]:,.2f}, P.O. {hit[3]}) on that "
                        f"list ({cite(r[5], r[6])}); the list does not say what the run is for")
    if runs:
        out.append("Lines printed inside a run of payments to named people:\n")
        out += [f"- {x}." for x in runs]
        out.append("")
    out.append("Not in the online record: what each line pays for, and whether the Code's 'employees' and 'elected "
               "municipal officials' cover each payee. An OPRA request for the purchase orders listed in "
               "`reports/member_payments.csv`, with their supporting documents, would answer it.\n")
    return "\n".join(out)


# ---- 6.13 Financial disclosure statements (outside record) ----

_PUBLIC_BODY = re.compile(r"(?i)\b(?:township|county|city|borough|state\s+of|board\s+of\s+education|boe|library|"
                          r"fire\s+department|police|rutgers|university|social\s+security|pers|pension|self[- ]employed)\b"
                          r"|^\s*nutley\s*$")
_ORG_FILLER = frozenset({"LLC", "LLP", "INC", "CO", "COMPANY", "CORP", "CORPORATION", "PC", "PA", "THE", "OF", "AND",
                         "LTD", "LP", "PLLC", "ESQ", "ESQS", "ESQUIRE", "ESQUIRES"})
_SECTION_NAMES = {"A": "income source", "B": "fees and honoraria", "C": "gifts", "D": "business interest",
                  "E": "real property"}


def org_keys(name: str) -> set[str]:
    """Keys a disclosed organisation is matched on: each name a 'DBA' or 'T/A' joins, without punctuation, filler
    words (LLC, INC, CO, THE ...) or a plural 's' ('Newark Pool Co. DBA Nutley Pool and Spa' -> NEWARKPOOL,
    NUTLEYPOOLSPA; 'NEWARK POOLS LLC' -> NEWARKPOOL)."""
    out = set()
    for part in re.split(r"(?i)\s+(?:d/?b/?a|t/a|trading\s+as)\s+", re.sub(r"['\u2019`.]", "", name)):
        toks = [t[:-1] if len(t) > 3 and t.endswith("S") else t
                for t in re.findall(r"[A-Z0-9]+", part.upper()) if t not in _ORG_FILLER]
        if toks:
            out.add("".join(toks))
    return out


_NEWS_TOPICS = (
    ("Board meetings (Sunshine notices, special meetings, reorganization)",
     r"(?i)sunshine\s+notice|special\s+meeting|reorgani[sz]ation|board\s+of\s+commissioners\s+meeting"),
    ("Litigation, appeals and settlements", r"(?i)\bcourt\b|\bappeal\w*|\blawsuit\b|\blitigation\b|\bsettle\w*"),
    ("Redevelopment, PILOTs and land use", r"(?i)redevelop\w*|\bPILOT\b|abatement|\bzoning\b|planning\s+board|warehouse"),
    ("Budget and taxes", r"(?i)\bbudget\b|\btax(?:es)?\b|\blevy\b|\baudit\b|\bbond\w*\b"),
)


def news_section(conn: sqlite3.Connection) -> str:
    """6.14: the Township's news releases that concern Board business, by topic, each with its date and file."""
    out = ["\n### 6.14 The Township's own statements (news releases on nutleynj.org)\n"]
    if not _has(conn, "township_news"):
        return "\n".join(out + ["No news releases have been imported (`python boc_news.py`).\n"])
    n, dup, rel, d0, d1 = conn.execute(
        "SELECT COUNT(*), SUM(duplicate_of IS NOT NULL), SUM(board_related = 1 AND duplicate_of IS NULL), "
        "MIN(published_on), MAX(published_on) FROM township_news").fetchone()
    out.append(f"The Township's News pages list **{n}** posts, published {d0} to {d1}; each is stored once "
               f"({dup or 0} re-posted with the same text were not added again). **{rel}** concern Board business "
               "(the Board, a commissioner, a measure, the budget, taxes, redevelopment or litigation); the rest are "
               "notices such as weather alerts and events. A news release is the Township's statement, not a Board "
               "action: a vote or an adoption is shown by the Board's own records, cited elsewhere in this report.\n")
    rows = conn.execute("SELECT n.published_on, n.title, n.source_file, p.text FROM township_news n "
                        "JOIN pages p ON p.source_file = n.source_file AND p.page_number = 1 "
                        "WHERE n.board_related = 1 AND n.duplicate_of IS NULL ORDER BY n.published_on").fetchall()
    for label, rx in _NEWS_TOPICS:
        hits = [(d, t.replace("|", "/"), f"`{src}`") for d, t, src, text in rows if re.search(rx, t + "\n" + text[:1500])]
        out.append(f"\n**{label}**: {len(hits)} posts.\n")
        if hits:
            out.append(table(["Published", "Title (as posted)", "File"], hits[-40:]))
            if len(hits) > 40:
                out.append(f"\n(The {len(hits) - 40} earlier posts are in `reports/township_news.csv`.)\n")
    write_csv("township_news.csv", ["published_on", "title", "board_related", "source_file", "url"],
              conn.execute("SELECT published_on, title, board_related, source_file, url FROM township_news "
                           "WHERE duplicate_of IS NULL ORDER BY published_on").fetchall())
    return "\n".join(out)


_PB_NAME = re.compile(r"\b(?:Mr|Ms|Mrs|Miss|Dr)\.?\s*[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+)?")


def _pb_mask(text: str | None) -> str:
    """Planning Board text with witnesses' and applicants' names taken out; the board's own members, the Mayor and
    commissioners keep theirs."""
    return _PB_NAME.sub(lambda m: m.group(0) if any(n in m.group(0) for n in PB_MEMBERS) else "[name]", text or "")


_PB_SUBJECT_OK = re.compile(r"(?i)^(?:\d|hearing|resolution|site\s+plan|application|redevelopment|ordinance|master\s+plan|"
                            r"historic|signage|subdivision|memorialization|section|amendment|preliminary|final|major|"
                            r"minor|relief|consistency|clover|franklin|kingsland|metro|innovation|roche|yantacaw|"
                            r"diamond|ciccolini|eisai|modern|housing|pre-prepared)")


_PB_ORD_NO = re.compile(r"(?i)\bOrdinance\s+(?:No\.?\s*)?(\d{4})\b")


def _pb_subject(sub: str | None, motion: str | None = None) -> str:
    """A vote's heading for the reports: a property, an application or a plan; a heading that may be a private
    person's name or address ('<name>, 5 Duncan Place') is withheld (the database keeps the minutes' words). When
    the heading's ordinance number is not the one the motion names (2026-03-04: heading "Ordinance No. 2608",
    motion "approve Ordinance 3608"), the motion's number is shown beside it."""
    if not sub or not _PB_SUBJECT_OK.match(sub) or re.match(r"^[A-Z][a-z]+\s+[A-Z][a-z]+\b[^,]{0,20},\s*\d", sub):
        return ""
    out = _pb_mask(sub)
    named, said = set(_PB_ORD_NO.findall(sub)), set(_PB_ORD_NO.findall(motion or ""))
    if named and said and not named & said:
        out += f" (the motion reads Ordinance {', '.join(sorted(said))})"
    return out


def _pb_quote(conn: sqlite3.Connection, day: str, rx: str, kind: str = "Planning Board minutes:%") -> tuple[str, str] | None:
    """The first passage matching ``rx`` in that day's Planning Board file of this kind: (quote, citation)."""
    for src, pg, text in conn.execute(
            "SELECT p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f USING (source_file) "
            "WHERE f.document_type = 'planning_board' AND f.meeting_date = ? AND f.title LIKE ? "
            "ORDER BY p.source_file, p.page_number", (day, kind)):
        m = re.search(rx, flat(text), re.S)
        if m:
            return m.group(0), cite(src, pg)
    return None


def planning_board_section(conn: sqlite3.Connection) -> str:
    """6.15: the Mayor's and a commissioner's seats on the Planning Board, from the Planning Board's own records."""
    out = ["\n### 6.15 The Mayor and a commissioner on the Planning Board\n"]
    if not _has(conn, "pb_member_records"):
        return "\n".join(out + ["The Planning Board's records have not been imported (`python boc_planning.py`).\n"])
    law = conn.execute("SELECT text, version FROM law_sections WHERE section = '40:55D-23'").fetchone()
    if law:
        out.append(f"N.J.S.A. 40:55D-23 ({cell(law[1])}) sets the classes of Planning Board members:\n")
        for spec in (r"Class I--the mayor or the mayor's designee in the absence of the mayor", r"Class III--a member of "
                     r"the governing body to be appointed by it\.", r"The terms of the members composing Class II and "
                     r"Class III shall be for one year or terminate at the completion of their respective terms of "
                     r"office, whichever occurs first"):
            out.append(f"> {_excerpt(law[0], spec)}\n")
    n_meet, n_canc, d0, d1 = conn.execute("SELECT COUNT(*), SUM(cancelled), MIN(meeting_date), MAX(meeting_date) "
                                          "FROM pb_meetings").fetchone()
    years_on = {r[0] for r in conn.execute("SELECT DISTINCT substr(meeting_date, 1, 4) FROM pb_meetings")}
    gaps = [str(y) for y in range(int(d0[:4]), int(d1[:4]) + 1) if str(y) not in years_on]
    files = conn.execute("SELECT COUNT(*), SUM(page_count), SUM(ocr_pages) FROM processed_files "
                         "WHERE document_type = 'planning_board'").fetchone()
    kinds = conn.execute("SELECT substr(title, 16, instr(title, ':') - 16), COUNT(*) FROM processed_files "
                         "WHERE document_type = 'planning_board' GROUP BY 1 ORDER BY 2 DESC").fetchall()
    skipped = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE source = 'portal_pb' AND status = 'skipped'"
                           ).fetchone()[0]
    out.append(f"The Planning Board's calendar on the Township's meetings portal lists **{n_meet}** meetings from "
               f"{d0} to {d1} ({n_canc or 0} cancelled; none listed in {', '.join(gaps) or 'no year'}). Its posted "
               f"files are stored once each: **{files[0]}** files, {files[1]:,} pages ({files[2]:,} read by OCR): "
               + ", ".join(f"{n} {k}" for k, n in kinds) + f". {skipped} plan sets and drawings are listed but not "
               "read. Only the Mayor's and the commissioner's lines are read from its minutes; the other members' "
               "votes are not listed in this section. These are Planning Board votes, never counted as "
               "Board of Commissioners votes.\n")
    # how each seat was filled, in the records
    out.append("**Appointments in the record.**\n")
    ap = conn.execute("SELECT p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f USING "
                      "(source_file) WHERE f.document_type = 'minutes' AND f.meeting_date = '2008-08-05' AND "
                      "p.text LIKE '%Planning Board%'").fetchall()
    for src, pg, text in ap:
        m = re.search(r"Commissioner Joseph P\. Scarpelli, will be appointed to serve as a Class \S+ member of the "
                      r"Planning Board.{0,120}?through May 2012", flat(text))
        if m:
            out.append(f"- The Board of Commissioners, Aug 5, 2008: \"{m.group(0)}\" ({cite(src, pg)}). No later "
                       "Board resolution naming a Class III member was found in the Board's online agendas, minutes "
                       "or resolutions.\n")
            break
    for day, rx in (("2016-06-15", r"Designation of Board Members by Mayor Scarpelli.{0,160}?Class III member"),
                    ("2016-07-06", r"Official Oath of Office and Oath of Allegiance was recited and executed by "
                                   r"Commissioner Thomas Evans as a Planning Board Member/Class III"),
                    ("2018-01-17", r"Commissioner Thomas J\.?\s*Evans was sworn in as a Member of the Board, Class III"),
                    ("2021-01-06", r"Commissioner Joseph Scarpelli \(officer\) took their Oaths of Office.{0,80}?2021")):
        q = _pb_quote(conn, day, rx)
        if q:
            out.append(f"- The Planning Board's minutes, {day}: \"{_pb_mask(q[0])}\" ({q[1]}).\n")
    # who sat, year by year
    seats = conn.execute(
        "SELECT substr(meeting_date, 1, 4), member_key, seat, COUNT(DISTINCT source_file), SUM(answer = 'PRESENT'), "
        "SUM(answer IN ('EXCUSED', 'ABSENT')) FROM pb_member_records WHERE kind = 'attendance' GROUP BY 1, 2, 3 "
        "ORDER BY 1, 3 DESC, 2").fetchall()
    mins = dict(conn.execute("SELECT substr(meeting_date, 1, 4), COUNT(*) FROM processed_files WHERE document_type = "
                             "'planning_board' AND title LIKE 'Planning Board minutes:%' GROUP BY 1"))
    out.append("\n**Who sat for the Board, by year** (the Planning Board's roll calls; minutes files per year in "
               "brackets):\n")
    out.append(table(["Year", "Member", "Seat on the roll call", "Roll calls", "Present", "Excused or absent"],
                     [(f"{y} [{mins.get(y, 0)}]", k.title(), s, n, p, e) for y, k, s, n, p, e in seats]))
    offices = conn.execute("SELECT member_key, start_date, COALESCE(end_date, '9999') FROM member_offices "
                           "WHERE office = 'Mayor'").fetchall()
    mayor_rows = conn.execute("SELECT meeting_date, member_key, source_file, page_number FROM pb_member_records "
                              "WHERE seat = 'Mayor'").fetchall()
    bad = [(d, k, src, pg) for d, k, src, pg in mayor_rows
           if not any(mk == k and a <= d < b for mk, a, b in offices)]
    out.append(f"\nEvery \"Mayor\" on these roll calls is the member the Board's own records show as Mayor on that "
               f"date: {len(mayor_rows) - len(bad)} of {len(mayor_rows)} lines agree" +
               (": the exceptions are " + "; ".join(f"{d} {k} ({cite(s, p)})" for d, k, s, p in bad) if bad else "")
               + ".\n")
    # their votes
    votes = conn.execute("SELECT member_key, seat, SUM(answer = 'YES'), SUM(answer = 'NO'), SUM(answer = 'ABSTAIN'), "
                         "SUM(answer NOT IN ('YES', 'NO', 'ABSTAIN')), MIN(meeting_date), MAX(meeting_date) "
                         "FROM pb_member_records WHERE kind = 'vote' GROUP BY 1, 2 ORDER BY 7").fetchall()
    out.append("\n**Their votes recorded by name.** Many Planning Board minutes give a vote only as \"unanimously "
               "passed\"; the table counts the votes the minutes list member by member.\n")
    out.append(table(["Member", "Seat", "Yes", "No", "Abstained", "Listed but not voting", "First", "Last"],
                     [(k.title(), s, y, n, a, o, d0_, d1_) for k, s, y, n, a, o, d0_, d1_ in votes]))
    odd = conn.execute("SELECT meeting_date, member_key, seat, answer, subject, motion, block_tally, source_file, "
                       "page_number FROM pb_member_records WHERE kind = 'vote' AND answer <> 'YES' "
                       "ORDER BY meeting_date").fetchall()
    out.append("\nVotes on which the Mayor or the commissioner did not vote yes:\n")
    out.append(table(["Date", "Member", "Seat", "Answer", "Item (heading in the minutes)", "All members' answers",
                      "Source"], [(d, k.title(), s, a, cell(_pb_subject(sub, mo), 110) or "(no heading)", t,
                                   cite(src, pg)) for d, k, s, a, sub, mo, t, src, pg in odd]))
    q = _pb_quote(conn, "2019-01-09", r"Upon a vote of the Board there was an unanimous approval of the\s*subdivision\s*application")
    if q:
        out.append(f"\nOn 2019-01-09 the minutes introduce that roll call with \"{q[0]}\" ({q[1]}), while the roll "
                   "call itself lists abstentions and absences.\n")
    both = conn.execute("SELECT meeting_date, answer, subject, motion, block_tally, source_file, page_number FROM "
                        "pb_member_records WHERE designee_also_voted = 1 ORDER BY meeting_date").fetchall()
    if both:
        out.append(f"\n**The Mayor and the Mayor's designee on the same vote.** On {len(both)} votes the minutes list "
                   "the Mayor and the member that meeting's roll call names as the \"Mayor's Designee\" as both "
                   "voting. N.J.S.A. 40:55D-23 describes Class I as \"the mayor or the mayor's designee in the absence "
                   "of the mayor\". The minutes do not say which seat each held on those votes.\n")
        out.append(table(["Date", "Mayor's answer", "Item (heading in the minutes)", "All members' answers", "Source"],
                         [(d, a, cell(_pb_subject(sub, mo), 110) or "(no heading)", t, cite(src, pg))
                          for d, a, sub, mo, t, src, pg in both]))
    # redevelopment: the Board refers, the Planning Board reports, the Board adopts
    refs = conn.execute("SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
                        "WHERE description LIKE '%Planning Board%' AND (description LIKE '%investigation%' OR "
                        "description LIKE '%refer%') ORDER BY meeting_date").fetchall()
    if refs:
        out.append("\n**Redevelopment: the two boards in sequence.** N.J.S.A. 40A:12A-6 requires the governing body, "
                   "by resolution, to authorize the Planning Board's preliminary investigation of an area; the "
                   "Planning Board holds the hearing and recommends; the governing body decides. The Mayor and the "
                   "commissioner vote at both stages. The Board's referrals on its agendas, with its own recorded "
                   "votes:\n")
        rows = []
        for d, mid, desc, src, pg in refs:
            tally = conn.execute("SELECT group_concat(v || ' ' || n, ', ') FROM (SELECT vote AS v, COUNT(*) AS n FROM "
                                 "votes WHERE measure_id = ? AND meeting_date = ? GROUP BY vote ORDER BY n DESC)",
                                 (mid, d)).fetchone()[0]
            rows.append((d, mid, cell(desc, 150), tally or "no roll call in the ledger", cite(src, pg)))
        out.append(table(["Date", "Measure", "Agenda text", "Board vote", "Source"], rows))
    redev = conn.execute(
        "SELECT meeting_date, block_seq, source_file, group_concat(member_key || ' (' || seat || ') ' || answer, '; '), "
        "MIN(subject), MIN(motion), MIN(page_number) FROM pb_member_records WHERE kind = 'vote' AND "
        "(motion LIKE '%redevelop%' OR subject LIKE '%redevelop%' OR motion LIKE '%in need of%' OR motion LIKE "
        "'%consistent%') GROUP BY source_file, block_seq ORDER BY meeting_date").fetchall()
    if redev:
        out.append("\nThe Planning Board's recorded votes on redevelopment matters (investigations, need "
                   "determinations, plan consistency reviews):\n")
        out.append(table(["Date", "The Board's members' answers", "Motion (from the minutes)", "Source"],
                         [(d, who.title(), cell(_pb_mask(mo or sub), 200), cite(src, pg))
                          for d, _, src, who, sub, mo, pg in redev]))
    # the Township's purchase of 777-789 Bloomfield Avenue
    q1 = _pb_quote(conn, "2025-08-27", r"All came to a unanimous decision to dissolve the condominium association\s*so "
                                       r"the property could legally be sold to the township")
    q2 = _pb_quote(conn, "2025-08-27", r"Commissioner Scarpelli, on behalf of the Nutley Board of Commissioners, "
                                       r"expressed.{0,200}?professional manner")
    bv = conn.execute("SELECT member_key, seat, answer, source_file, page_number FROM pb_member_records WHERE "
                      "meeting_date = '2025-08-27' AND kind = 'vote' AND subject LIKE '777%'").fetchall()
    if q1 and bv:
        pay = conn.execute("SELECT COUNT(*), SUM(amount), MIN(meeting_date), MAX(meeting_date) FROM payments "
                           "WHERE vendor LIKE '777 NUTLEY%'").fetchone()
        out.append("\n**777-789 Bloomfield Avenue (special meeting, Aug 27, 2025).** The Planning Board heard the "
                   f"owners' subdivision and variance application: \"{q1[0]}\" ({q1[1]}). On the vote, "
                   + "; ".join(f"{s} {k.title()}: {a.lower()}" for k, s, a, _, _ in bv) +
                   f" ({cite(bv[0][3], bv[0][4])})." + (f" Afterwards: \"{q2[0]}\" ({q2[1]})." if q2 else "") +
                   " The minutes state no relationship between the owners and a Board member; what Commissioner Tucci said "
                   "about one is quoted in section 2.1 of [who_sells_to_whom.md](who_sells_to_whom.md), with the four owners' "
                   "names from the application." + (f" The Board's bill lists show {pay[0]} payments to 777 NUTLEY, LLC totalling "
                   f"${pay[1]:,.2f} ({pay[2]} to {pay[3]}; section 6.6)." if pay and pay[0] else "") + "\n")
    write_csv("planning_board_member_records.csv",
              ["meeting_date", "member_key", "seat", "kind", "answer", "note", "subject", "all_members_answers",
               "designee_also_voted", "source_file", "page_number"],
              [(d, k, s, kd, a, n, _pb_subject(sub, mo), t, dv, src, pg)
               for d, k, s, kd, a, n, sub, mo, t, dv, src, pg in
               conn.execute("SELECT meeting_date, member_key, seat, kind, answer, note, subject, motion, block_tally, "
                            "designee_also_voted, source_file, page_number FROM pb_member_records "
                            "ORDER BY meeting_date, block_seq")])
    out.append("\nEvery line above is in `reports/planning_board_member_records.csv` (names other than the Mayor's "
               "and commissioners' removed).\n")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 6.16 The Township's other boards
# ---------------------------------------------------------------------------

# First names that start a private person's name in the other boards' minutes ('John Simko', 'Greg Palma'); a
# name after one of these is masked unless it is a Board member's surname or a place ('Kelly Street').
_FIRST_NAMES = frozenset("""
aaron adam al alan albert alex alexander alfred alice allison amanda amy andrea andrew angela ann anna anne anthony
antonio arthur barbara ben benjamin betty beverly bill bob bonnie brad brandon brenda brian bruce carl carla carmen
carol caroline catherine charles cheryl chris christina christine christopher cindy claire craig cynthia dale dan
daniel danielle dante david dawn dean debbie deborah debra denise dennis diana diane dominic donald donna dorothy
doug douglas edward eileen elaine elizabeth ellen emily eric erin eugene evelyn frances francis frank fred gail
gary george gerald gina gloria grace greg gregory harold harry heather helen henry irene jack jacqueline james jamie
jane janet janice jason jean jeanne jeff jeffrey jennifer jeremy jerry jessica jill jim jimmy joan joanne joe joel
john johnny jon jonathan jose joseph joshua joyce judith judy julia julie justin karen kate katherine kathleen
kathy keith ken kenneth kevin kim kimberly larry laura lauren lawrence leonard linda lisa lori louis louise lucy
luis luke lynn margaret maria marie marilyn mark martha martin mary matt matthew maureen megan melissa michael
michele michelle mike nancy nicholas nick nicole norma pamela pat patricia patrick paul paula peggy peter philip
phyllis rachel ralph raymond rebecca richard rick rita robert robin roger ronald rose ruth ryan sal salvador
salvatore sally samuel sandra sara sarah scott sean sharon shirley stephanie stephen steve steven sue susan suzanne
teresa terry theresa thomas timothy tina todd tom tony tracy valerie victor vincent virginia walter wayne william
""".split())
_NOT_A_SURNAME = re.compile(r"^(?:Street|St|Avenue|Ave|Place|Road|Rd|Lane|Drive|Terrace|Park|Square|Hall|House|Manor|"
                            r"Homestead|Club|Garden|Way|Boulevard|Court|Crescent|Parkway|Day|School|Field|Center|"
                            r"Township|Nutley|Board|Commission|Committee|County|State)$")
_BOARD_SURNAMES = frozenset(("Cocchiola", "Evans", "Kelly", "Orechio", "Petracco", "Rogers", "Scarpelli", "Tucci"))
_HONORIFIC_NAME = re.compile(r"\b(?:Mr|Ms|Mrs|Miss|Dr)\.?\s*(?P<full>(?:[A-Z][\w'’-]+\s+)?(?P<last>[A-Z][\w'’-]+))")
_FIRST_LAST = re.compile(r"\b(?P<first>[A-Z][a-z]+)\s+(?:[A-Z]\.\s+)?(?P<last>[A-Z][\w'’-]+)")


def _people_masker(texts: Iterable[str]):
    """A masker for the other boards' quotes. Their members, residents and staff are private persons here: 'Mr.
    Levendusky', 'John Simko' and, once one of them is seen that way anywhere in these quotes, 'Levendusky' alone
    become [name]. These records name the Board's members by title ('Commissioner Tucci', 'Mayor Kelly'), and those
    keep their names; anyone named 'Mr.'/'Ms.' is masked, whatever the surname. Officials named by their office keep
    theirs ('Township Attorney Bruno', 'Superintendent Glazer')."""
    full: set[str] = set()
    last: set[str] = set()
    for t in texts:
        for m in _HONORIFIC_NAME.finditer(t):
            if m.group("last") not in _BOARD_SURNAMES:     # 'Mr. <first> Scarpelli' is masked, the surname kept
                full.add(m.group("full"))
                last.add(m.group("last"))
        for m in _FIRST_LAST.finditer(t):
            if m.group("first").lower() in _FIRST_NAMES and m.group("last") not in _BOARD_SURNAMES \
                    and not _NOT_A_SURNAME.match(m.group("last")):
                last.add(m.group("last"))
    names = sorted(full | last, key=len, reverse=True)
    bare = re.compile(r"\b(?:" + "|".join(map(re.escape, names)) + r")\b") if names else None

    def mask(t: str) -> str:
        t = _HONORIFIC_NAME.sub("[name]", t)
        if bare:                                          # full names first: 'Jeanne Van Steen' -> 'Jeanne [name]'
            t = bare.sub("[name]", t)
        t = _FIRST_LAST.sub(lambda m: "[name]" if m.group("first").lower() in _FIRST_NAMES
                            and m.group("last") not in _BOARD_SURNAMES and not _NOT_A_SURNAME.match(m.group("last"))
                            else m.group(0), t)
        t = re.sub(r"\b([A-Z][a-z]+)\s+\[name\]", lambda m: "[name]" if m.group(1).lower() in _FIRST_NAMES
                   else m.group(0), t)
        return re.sub(r"\[name\](?:\s+\[name\])+", "[name]", t)
    return mask


def _window(text: str, rx: str, before: int = 170, after: int = 230) -> str:
    """The part of a long sentence around the first match of ``rx`` (cut at spaces, marked with '…'); an attendance
    table run into the sentence ('... Michels E Mr. Levendusky was re-appointed by Mayor Kelly') is cut off."""
    m = re.search(rx, text)
    marks = [x for x in re.finditer(r"\s[PAE](?:\s\(via Zoom\))?\s(?=[A-Z\[])", text) if m and x.end() <= m.start()]
    if len(marks) >= 3:
        text = "…" + text[marks[-1].end():]
        m = re.search(rx, text)
    if not m or len(text) <= before + after + 40:
        return text
    a, b = max(0, m.start() - before), min(len(text), m.end() + after)
    if a:
        a = text.find(" ", a) + 1
    if b < len(text):
        b = text.rfind(" ", 0, b)
    return ("…" if a else "") + text[a:b].strip() + ("…" if b < len(text) else "")


def other_boards_section(conn: sqlite3.Connection) -> str:
    """6.16: the zoning, historic preservation, rent leveling, shade tree and library boards: what the Township's
    portal lists for them, and every sentence in their records that names the Board or one of its members."""
    out = ["\n### 6.16 The Township's other boards\n"]
    if not _has(conn, "board_meetings"):
        return "\n".join(out + ["The other boards' records have not been imported (`python boc_boards.py`).\n"])
    laws = []
    for sec, rx in (("40:55D-69", r"No member may hold any elective office or position under the municipality\."),
                    ("40:55D-107", r"The mayor or, if so specified by ordinance, the chairman of the planning board "
                                   r"shall appoint all members of the commission"),
                    ("40:64-1", r"The members and alternate members shall be appointed by the mayor or other chief "
                                r"executive officer of the municipality"),
                    ("40:54-9", r"one of whom shall be the mayor or other chief executive officer of the "
                                r"municipality")):
        r = conn.execute("SELECT text, version FROM law_sections WHERE section = ?", (sec,)).fetchone()
        m = re.search(rx, flat(r[0])) if r else None
        if m:
            laws.append((sec, m.group(0), r[1]))
    if laws:
        out.append("The law keeps elected officials off the zoning board, has the Mayor appoint the historic "
                   "preservation and shade tree commissions, and makes the Mayor a member of the library board:\n")
        what = {"40:55D-69": "zoning board of adjustment", "40:55D-107": "historic preservation commission",
                "40:64-1": "shade tree commission", "40:54-9": "library board of trustees (the Mayor is a member)"}
        out += [f"- N.J.S.A. {s} ({what[s]}; {v}): \"{q}\"" for s, q, v in laws]
    rows = []
    for board, y0, y1, n, canc, listed in conn.execute(
            "SELECT board, substr(MIN(meeting_date), 1, 4), substr(MAX(meeting_date), 1, 4), COUNT(*), "
            "SUM(cancelled), SUM(doc_count) FROM board_meetings GROUP BY 1 ORDER BY 4 DESC"):
        st = conn.execute("SELECT COUNT(*), COALESCE(SUM(page_count), 0), COALESCE(SUM(ocr_pages), 0) FROM "
                          "processed_files WHERE document_type = 'other_board' AND title LIKE ?",
                          (board + " %",)).fetchone()
        skipped = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE status = 'skipped' AND title LIKE ?",
                               (board + " attachment:%",)).fetchone()[0]
        rows.append((board, f"{y0}-{y1}", n, canc, listed, st[0], f"{st[1]:,} ({st[2]:,} OCR)", skipped))
    out.append("\nWhat the Township's meetings portal lists for each board, and what is stored (each file once; "
               "residents' and businesses' property applications are listed but not fetched: they are private "
               "papers and say nothing of the Board):\n")
    out.append(table(["Board", "Years listed", "Meetings", "Cancelled", "Files listed", "Files stored", "Pages",
                      "Applications not fetched"], rows))
    lib = conn.execute("SELECT COUNT(*), SUM(doc_count) FROM board_meetings WHERE board = 'Library Board of "
                       "Trustees'").fetchone()
    if lib and lib[0] and not lib[1]:
        out.append(f"\nThe Library Board of Trustees' {lib[0]} listed meetings carry no files on the portal, so the "
                   "Mayor's seat there (N.J.S.A. 40:54-9) cannot be read from the Township's records.\n")
    ment = conn.execute("SELECT meeting_date, board, kind, member_key, title_used, quote, source_file, page_number "
                        "FROM board_mentions ORDER BY meeting_date, source_file, page_number").fetchall()
    if not ment:
        return "\n".join(out)
    mask = _people_masker(r[5] for r in ment)
    by_board = Counter(r[1] for r in ment)
    zb = conn.execute("SELECT COUNT(*), COALESCE(SUM(page_count), 0) FROM processed_files WHERE document_type = "
                      "'other_board' AND title LIKE 'Zoning Board of Adjustment minutes:%'").fetchone()
    out.append(f"\n**Where the Board and its members appear in these records.** {len(ment)} sentences name the Board "
               "of Commissioners, or a commissioner or the Mayor by title (" +
               ", ".join(f"{b}: {n}" for b, n in by_board.most_common()) + "). A surname without a title is not "
               "counted, because these boards' members and the residents before them share some of the members' "
               "surnames." + (f" The Zoning Board of Adjustment's {zb[0]} minutes files ({zb[1]:,} pages) name "
                               "neither the Board nor any of its members." if zb and zb[0] and
                               "Zoning Board of Adjustment" not in by_board else "") +
               " Other people named in these sentences are shown as [name].\n")
    grouped: dict[tuple, list] = {}
    for d, b, kind, key, title, q, src, pg in ment:
        g = grouped.setdefault((d, b, src, pg, q), [])
        who = f"{key.title()} ({title})" if kind == "member" else f"the Board ({title})"
        if who not in g:
            g.append(who)
    rows = []
    for (d, b, src, pg, q), who in grouped.items():
        names = [w.split(" (")[0] for w in who if not w.startswith("the Board")]
        rx = (r"(?i)\b(?:Commissioners?|Comm\.|Mayor)\b[^.]{0,40}?\b(?:" + "|".join(names) + r")\b") if names \
            else r"Commissioners"
        rows.append((d, b, "; ".join(who), cell(mask(_window(q, rx)), 420), cite(src, pg)))
    out.append(table(["Date", "Board", "Named (title as printed)", "What the record says", "Source"], rows))
    own = conn.execute("SELECT p.text, p.source_file, p.page_number FROM pages p JOIN board_mentions m USING "
                       "(source_file, page_number) WHERE m.quote LIKE '%capacity of properties%owner%'").fetchone()
    if own:
        m = re.search(r"To recommend four township-owned properties be designated as\s*historic landmarks", flat(own[0]))
        if m:
            out.append(f"\nThe \"properties' owner\" in the {own[1][:10]} minutes is the Township: the same page "
                       f"lists \"{m.group(0)}\" ({cite(own[1], own[2])}).\n")
    rl = [r for r in ment if r[1] == "Rent Leveling Board"]
    if rl:
        o = conn.execute("SELECT group_concat(meeting_date || ' ' || action || ': ' || n || ' ' || vote, '; ') FROM "
                         "(SELECT meeting_date, action, vote, COUNT(*) AS n FROM votes WHERE measure_id = 'ORD 3581' "
                         "GROUP BY 1, 2, 3 ORDER BY 1)").fetchone()[0]
        ag = conn.execute("SELECT group_concat(meeting_date || ' (' || replace(item_type, 'ordinance_', '') || ')', "
                          "', ') FROM (SELECT DISTINCT meeting_date, item_type FROM agenda_items WHERE measure_id = "
                          "'ORD 3581' ORDER BY 1)").fetchone()[0]
        hdr = conn.execute("SELECT title, source_file, page_number FROM ordinance_headers WHERE ord_no = '3581' AND "
                           "file_kind = 'adopt' ORDER BY source_file LIMIT 1").fetchone()
        if o and hdr:
            out.append(f"\nThe Rent Leveling Board's minutes of {', '.join(sorted({r[0] for r in rl}))} refer to the "
                       "Commissioners amending the sewer billing. The Board's own records for those months: Ordinance "
                       f"3581, \"{cell(hdr[0], 160)}\" ({cite(hdr[1], hdr[2])}), on the Board's agendas {ag}; "
                       f"recorded votes {o}. The minutes do not name an ordinance; the two are set side by side, "
                       "not matched.\n")
    write_csv("other_board_mentions.csv", ["meeting_date", "board", "named", "quote_names_masked", "source_file",
                                           "page_number"],
              [(d, b, "; ".join(who), mask(q), src, pg) for (d, b, src, pg, q), who in grouped.items()])
    out.append("\nEvery sentence is in `reports/other_board_mentions.csv` (other people's names removed). The "
               "boards' own agendas, minutes and resolutions are searchable through the agent, labelled with the "
               "board's name.\n")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# The Township website (boc_site.py): its roster since 1912, its list of mayors, its members' biographies
# ---------------------------------------------------------------------------

_ROSTER_SRC = "undated_township_page_board-of-commissioners-1912-to-present.html"
_MAYORS_SRC = "undated_township_page_township-of-nutley-mayors.html"
_MONTH_NO = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                         "september", "october", "november", "december"), 1)}


def _bare_name(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"(?i)^dr\.?\s+", "", name)).strip().lower()


def _printed_month(period: str, which: str) -> int | None:
    """The month a printed period names at its start ('February - May 2012') or its end ('2020 - May 2022')."""
    part = period.split("-")[0 if which == "start" else -1]
    m = re.search(r"(?i)\b(" + "|".join(_MONTH_NO) + r")\b", part)
    return _MONTH_NO[m.group(1).lower()] if m else None


def _mayor_terms(conn: sqlite3.Connection, person: str) -> list[tuple[str, str | None, str, int]]:
    rows = conn.execute("SELECT start_date, end_date, source_file, page_number FROM member_offices WHERE office = "
                        "'Mayor' AND person = ? ORDER BY start_date", (person,)).fetchall()
    out, seen = [], set()
    for r in rows:
        if (r[0], r[1]) not in seen:
            seen.add((r[0], r[1]))
            out.append(tuple(r))
    return out


def township_roster_section(conn: sqlite3.Connection) -> str:
    if not _has(conn, "township_roster"):
        return ""
    rows = conn.execute("SELECT list, position, name, years, first_year, last_year, open_ended, member_key, "
                        "source_file FROM township_roster ORDER BY list, position, first_year DESC").fetchall()
    if not rows:
        return ""
    com = [r for r in rows if r[0] == "commissioners"]
    may = [r for r in rows if r[0] == "mayors"]
    out = ["\n### 3.2 The Township website's roster since 1912 and its list of mayors\n",
           f"The Township's website publishes a roster of the Board of Commissioners and a list of the Township's "
           f"mayors, each \"1912 to Present\" ({cite(_ROSTER_SRC, 1)}, {cite(_MAYORS_SRC, 1)}). They are the "
           f"Township's own lists, not Board records. Their years are copied as printed, including periods printed "
           f"with no end year (\"2000-\"). The roster prints "
           f"years for {sum(1 for r in com if r[3])} of its {len(com)} names. A member is matched by full name only. "
           "The roster also lists earlier commissioners who share a member's surname (Carl A. Orechio, 1956-1968; "
           "Frank A. Cocchiola, 1972-2000; John V. Kelly, 1988-1996; George A. Rogers, no years printed). The "
           "lists do not say whether any of them are related, and this report does not either.\n"]
    persons = sorted({(t.key, t.person) for t in TERMS}, key=lambda kp: (
        MEMBER_ORDER.index(kp[0]) if kp[0] in MEMBER_ORDER else 99, term_window(*kp)[0] or "0000"))
    body, notes = [], []
    for key, person in persons:
        mine = [r for r in com if r[7] == key and _bare_name(r[2]) == _bare_name(person)]
        mayor = [r for r in may if r[7] == key and _bare_name(r[2]) == _bare_name(person)]
        start, end = term_window(key, person)
        terms = _mayor_terms(conn, person)
        rec = f"{start or 'before the online records (2008)'} to {end or 'present'}"
        if terms:
            rec += "; Mayor " + "; ".join(f"{a} to {b or 'present'}" for a, b, _, _ in terms)
        check = []
        for r in mine:
            if start and r[4] and int(start[:4]) != r[4]:
                check.append(f"the roster's first year ({r[4]}) is not the record's ({start[:4]})")
            if end and (r[6] or (r[5] and int(end[:4]) != r[5])):
                check.append(f"the roster prints \"{r[3]}\"; the record ends the term {end}")
            if not end and not r[6]:
                check.append(f"the roster prints \"{r[3]}\"; the record shows the member still serving")
        for r in mayor:
            hit = [t for t in terms if r[4] and int(t[0][:4]) <= (r[5] or 9999) and int((t[1] or "9999")[:4]) >= r[4]]
            if r[4] and r[4] >= 2008 and not hit:
                check.append(f"no Mayor term in the record matches \"{r[3]}\"")
            for t in hit:
                mo = _printed_month(r[3], "start")
                if mo and int(t[0][:4]) == r[4] and int(t[0][5:7]) != mo:
                    notes.append(f"- The website prints {person}'s period as Mayor as \"{r[3]}\"; the record "
                                 f"dates it from {t[0]} ({cite(t[2], t[3])}).")
        body.append((person, "; ".join(r[3] or "(no years printed)" for r in mine) or "(not on the roster)",
                     "; ".join(r[3] for r in mayor) or "", rec,
                     "; ".join(check) or ("agrees" if start or end or mine else "")))
    out.append(table(["Member", "Roster (as printed)", "Mayor (as printed)", "The online record",
                      "Set side by side"], body))
    if notes:
        out.append("\n" + "\n".join(notes))
    out.append("\nThe roster's years start before the online record for these members: "
               + "; ".join(f"{r[2]} \"{r[3]}\"" for r in com if r[7] and r[4] and r[4] < 2008) + ". The record "
               "itself starts in 2008, so those first years cannot be checked against it.\n")
    out.append("\nThe whole roster, row by row as printed (names only where the page prints no years):\n")
    out.append(table(["Name", "Years served (as printed)"], [(r[2], r[3]) for r in com]))
    out.append("\nThe list of mayors, as printed:\n")
    grouped: dict[str, list[str]] = {}
    for r in may:
        grouped.setdefault(r[2], []).append(r[3])
    out.append(table(["Name", "Years as Mayor (as printed)"], [(n, "; ".join(p)) for n, p in grouped.items()]))
    write_csv("township_roster.csv", ["list", "position", "name", "years_as_printed", "first_year", "last_year",
                                      "open_ended", "member_key", "source_file"],
              [r[0:9] for r in rows])
    out.append("\nBoth lists are in `reports/township_roster.csv`.\n")
    return "\n".join(out)


# Organisations each member's Township biography names, set beside the Board's measures and payments.
# (member, biography page, organisation, the biography's words, agenda patterns, payee pattern)
_BIO_ORGS = (
    ("TUCCI", "undated_township_page_commissioner-mauro-g-tucci.html", "Northwest Essex Community Healthcare Network",
     r"CEO of Northwest Essex Community Healthcare", ("%Northwest Essex%",), "NORTHWEST ESSEX%", r"Northwest\s+Essex"),
    ("TUCCI", "undated_township_page_commissioner-mauro-g-tucci.html", "Nutley Family Service Bureau",
     r"Family Service Bureau Charity Ball", ("%Family Service Bureau%",), "NUTLEY FAMILY SERVICE%",
     r"Family\s+Service\s+Bureau"),
    ("TUCCI", "undated_township_page_commissioner-mauro-g-tucci.html", "Essex County Utilities Authority",
     r"Chair of the Essex County Utilities Authority", ("%Utilities Authority%",), "ESSEX C%UTILITIES AUTH%",
     r"Utilities\s+Authority"),
    ("SCARPELLI", "undated_township_page_commissioner-dr-joseph-p-scarpelli.html", "Nutley Family Service Bureau",
     r"Board of Directors of the Nutley Family Service Bureau", ("%Family Service Bureau%",),
     "NUTLEY FAMILY SERVICE%", r"Family\s+Service\s+Bureau"),
    ("SCARPELLI", "undated_township_page_commissioner-dr-joseph-p-scarpelli.html",
     "American Red Cross (Montclair/Glen Ridge/Nutley chapter)", r"chapter of the American Red Cross",
     ("%Red Cross%",), "%RED CROSS%", r"Red\s+Cross"),
    ("SCARPELLI", "undated_township_page_commissioner-dr-joseph-p-scarpelli.html", "Essex County College",
     r"Essex County College Board of Trustees", ("%Essex County College%",), "ESSEX COUNTY COLLEGE%",
     r"Essex\s+County\s+College"),
    ("KELLY", "undated_township_page_Mayor-John-V-Kelly-III.html", "Nutley Family Service Bureau",
     r"board of Nutley Family Service", ("%Family Service Bureau%",), "NUTLEY FAMILY SERVICE%",
     r"Family\s+Service\s+Bureau"),
    ("KELLY", "undated_township_page_Mayor-John-V-Kelly-III.html",
     "Nutley-Belleville Columbus Day Parade Committee", r"Columbus Day Parade Committee",
     ("%Columbus Day%Parade%", "%Columbus Day%Committee%", "%Parade%Columbus Day%"), None,
     r"Columbus\s+Day.{0,60}(?:Parade|Committee)"),
    ("KELLY", "undated_township_page_Mayor-John-V-Kelly-III.html", "St. Patrick's Day Parade Committee",
     r"St\. Patrick's Day Parade Committee", ("%St. Patrick%Parade%",), None, r"Patrick'?s?\s+Day.{0,40}Parade"),
    ("KELLY", "undated_township_page_Mayor-John-V-Kelly-III.html", "John V. Kelly Memorial Foundation",
     r"Kelly Memorial Foundation", ("%Kelly Memorial%",), None, r"Kelly\s+Memorial"),
    ("EVANS", "undated_township_page_commissioner-thomas-j-evans.html", "Nutley Free Public Library",
     r"Board of Trustees for the Nutley Free Public Library", ("%Nutley Public Library%", "%Free Public Library%"),
     "NUTLEY %PUBLIC LIBRARY%", r"(?:Nutley|Free)\s+Public\s+Library"),
)


_BIO_SPLIT = re.compile(r"(?<!\bSt\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMrs\.)"
                        r"(?<!\bInc\.)(?<!\b[A-Z]\.)(?<=[.!?])\s+|\n")
# the member each biography is about (the Board's current members)
_BIO_PERSON = {"TUCCI": "Mauro G. Tucci", "SCARPELLI": "Joseph P. Scarpelli", "KELLY": "John V. Kelly, III",
               "EVANS": "Thomas J. Evans", "PETRACCO": "Alphonse Petracco"}


def _bio_sentence(conn: sqlite3.Connection, src: str, rx: str) -> str | None:
    row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = 1", (src,)).fetchone()
    if not row:
        return None
    for s in _BIO_SPLIT.split(row[0]):
        if re.search(rx, s, re.I):
            return s.strip()
    return None


def _org_measures(conn: sqlite3.Connection, likes: Sequence[str], name_rx: str) -> list[tuple]:
    """(date, measure, words, source, page) for each Board measure naming the organisation: agenda items, and
    resolutions printed in full in typed minutes ('No. 170-09 WHEREAS, the Township of Nutley and ...')."""
    found: dict[tuple[str, str], tuple] = {}
    skip = copies(conn)
    for like in likes:
        for md, mid, desc, src, pg in conn.execute(
                "SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items WHERE "
                "description LIKE ? AND measure_id IS NOT NULL AND meeting_date IS NOT NULL", (like,)):
            if src not in skip:
                found.setdefault((md, mid), (flat(desc), src, pg))
    for src, pg, md, text in conn.execute(
            "SELECT p.source_file, p.page_number, f.meeting_date, p.text FROM pages p JOIN processed_files f USING "
            f"(source_file) WHERE f.document_type = 'minutes' AND f.meeting_date IS NOT NULL AND p.text LIKE ? AND {OWN_PAGE}",
            (likes[0],)):
        if src in skip:
            continue
        for m in re.finditer(r"No\.\s*(\d{1,3}-\d{2})\s+(WHEREAS,.{0,500})", flat(text)):
            if re.search(name_rx, m.group(2)[:400], re.I):
                found.setdefault((md, f"RES {m.group(1)}"), (m.group(2)[:200], src, pg))
    return sorted((k[0], k[1], *v) for k, v in found.items())


def _law_clause(conn: sqlite3.Connection, citation: str, rx: str) -> str | None:
    if not _has(conn, "law_sections"):
        return None
    row = conn.execute("SELECT text FROM law_sections WHERE citation = ?", (citation,)).fetchone()
    m = re.search(rx, flat(row[0])) if row else None
    return m.group(0) if m else None


def bios_section(conn: sqlite3.Connection) -> str:
    if not conn.execute("SELECT 1 FROM processed_files WHERE document_type = 'township_page' LIMIT 1").fetchone():
        return ""
    out = ["\n### 6.17 What the Township's website says about its members, set beside the record\n",
           "Each commissioner has a biography on the Township's website. These are the Township's own published "
           "descriptions of its officials, not Board records, and they give no dates for the roles they mention. "
           "They name organisations the members led or served. Below, each one is set beside the Board's "
           "measures that name the organisation, the member's recorded vote on each, and the bill-list payments "
           "made to it. Only measures from the member's time on the Board are counted. Because the biographies "
           "give no dates, the record cannot show whether a vote fell while the member held the role.\n"]
    d = _law_clause(conn, "N.J.S.A. 40A:9-22.5", r"d\. No local government officer or employee shall act in his "
                    r"official capacity.*?independence of judgment;")
    i = _law_clause(conn, "N.J.S.A. 40A:9-22.3", r"d\. \"Interest\" means.*?labor union;")
    if d and i:
        out.append(f"The Local Government Ethics Law says: \"{d}\" (N.J.S.A. 40A:9-22.5), and it defines interest "
                   f"this way: \"{i}\" (N.J.S.A. 40A:9-22.3). Whether any vote below involved a conflict is for "
                   "the Local Finance Board to decide, not this report. The record shows only how each member "
                   "voted.\n")
    rows, detail, csv_rows = [], [], []
    for key, src, org, bio_rx, likes, payee, name_rx in _BIO_ORGS:
        said = _bio_sentence(conn, src, bio_rx)
        if not said:
            continue
        start, end = term_window(key, _BIO_PERSON.get(key, ""))
        measures = [m for m in _org_measures(conn, likes, name_rx)
                    if (not start or m[0] >= start) and (not end or m[0] < end)]   # only while the member sat
        votes = Counter()
        for md, mid, words, msrc, mpg in measures:
            cast = conn.execute("SELECT vote, source_file, page_number, vote_basis FROM votes WHERE measure_id = ? "
                                "AND meeting_date = ? AND commissioner = ? ORDER BY vote_basis = 'certified_grid' "
                                "DESC", (mid, md, key)).fetchall()
            v = cast[0] if cast else None
            votes[v[0] if v else "no vote online"] += 1
            csv_rows.append((key, org, md, mid, v[0] if v else "", words, msrc, mpg, v[1] if v else "",
                             v[2] if v else ""))
            if v and v[0] in ("ABSTAIN", "NAY"):
                said = vote_words(conn, key, md, mid)
                detail.append((key, org, md, mid, v[0], said, cite(v[1], v[2])))
        pay = conn.execute("SELECT COUNT(*), ROUND(SUM(amount), 2), MIN(meeting_date), MAX(meeting_date) FROM "
                           "payments WHERE vendor LIKE ?", (payee,)).fetchone() if payee and _has(conn, "payments") \
            else (0, None, None, None)
        years = sorted({m[0][:4] for m in measures})
        rows.append((key.title(), org, f"\"{cell(said, 160)}\" ({cite(src, 1)})",
                     f"{len(measures)}" + (f" ({years[0]}–{years[-1]})" if years else "")
                     + (f", from the member's first meeting ({start})" if start else ""),
                     ", ".join(f"{k} {n}" for k, n in sorted(votes.items(), key=lambda kv: -kv[1])) or "-",
                     (f"{pay[0]}, ${pay[1]:,.2f} ({pay[2][:4]}–{pay[3][:4]})" if pay[0] else "none in the lists")))
    if not rows:
        return ""
    out.append(table(["Member", "Organisation", "The biography says", "Board measures naming it",
                      "The member's recorded votes on them", "Bill-list payments to it"], rows))
    out.append("\nThe Township's payments to the Nutley Free Public Library are set by law: \"there shall annually "
               "be raised by taxation a sum equal to one-third of a mill\" for the library (N.J.S.A. 40:54-8, a.), "
               "so they are not a choice the Board makes each year.\n" if any(r[0] == "EVANS" for r in _BIO_ORGS)
               else "")
    if detail:
        out.append("\nEach recorded abstention or NAY on those measures, with the member's own words where the "
                   "minutes print them:\n")
        out.append(table(["Member", "Organisation", "Date", "Measure", "Vote", "Words on the record", "Source"],
                         [(k.title(), o, md, mid, v, w, c) for k, o, md, mid, v, w, c in detail]))
    # the measures' own words are left out: many name private persons (a parade's honorees, a retiring firefighter),
    # and the file and page lead to them
    write_csv("member_bio_organizations.csv", ["member", "organisation", "meeting_date", "measure_id", "vote",
                                               "measure_source", "measure_page", "vote_source", "vote_page"],
              [r[:5] + r[6:] for r in csv_rows])
    out.append("\nEvery measure is in `reports/member_bio_organizations.csv`. Recorded votes of the Board's other "
               "members on the same measures are in the vote ledger.\n")
    return "\n".join(out)


def disclosures_section(conn: sqlite3.Connection) -> str:
    """6.13: the Financial Disclosure Statements the user downloaded: the commissioners' own, and every disclosed
    organisation that is also a Township payee or a campaign donor's organisation or employer (name matches)."""
    out = ["\n### 6.13 Financial disclosure statements (outside record supplied by the user)\n"]
    if not _has(conn, "disclosure_statements"):
        return "\n".join(out + ["No financial disclosure statements have been imported.\n"])
    files = conn.execute("SELECT COUNT(*), SUM(statements), SUM(kept) FROM disclosure_files").fetchone()
    n, filers, y0, y1 = conn.execute("SELECT COUNT(*), COUNT(DISTINCT filer), MIN(year_of_service), "
                                     "MAX(year_of_service) FROM disclosure_statements").fetchone()
    out.append(f"Statements filed under the Local Government Ethics Law, as the form says: \"This Financial Disclosure "
               f"Statement is required annually of all local government officers in accordance with N.J.S.A. "
               f"40A:9-22.1 et seq., the Local Government Ethics Law.\" The user downloaded **{files[0]}** files from "
               f"the Division of Local Government Services' public search ({files[1]} statements); **{n}** statements "
               f"list a Nutley position ({filers} filers, years of service {y0}–{y1}) and are kept, each once. Each is "
               f"cited by its FDS number, the user's file and its page. Not printed here: spouses' and dependents' "
               f"names, and any income source that is a person's name (shown as [private individual]); DLGS's public copy "
               f"already withholds addresses under Daniel's Law. Only the statements in the user's files are here, "
               f"so a year missing below was not among them.\n")
    # the commissioners' own statements
    rows = []
    for key, yr, fid, filed, fname, p0, p1 in conn.execute(
            "SELECT member_key, year_of_service, fds_id, filed_on, file_name, page_start, page_end FROM "
            "disclosure_statements WHERE member_key IS NOT NULL ORDER BY member_key, year_of_service"):
        items = conn.execute("SELECT section, public_name, whose FROM disclosure_items WHERE fds_id = ? AND none_reported = 0 "
                             "ORDER BY section, line_no", (fid,)).fetchall()
        def col(sec: str) -> str:
            got = [f"{nm} ({wh})" if wh else nm for s_, nm, wh in items if s_ == sec]
            return "; ".join(f"{k} ×{v}" if v > 1 else k for k, v in Counter(got).items()) or "none"
        pos = "; ".join(f"{p} ({a})" for p, a in conn.execute(
            "SELECT position, agency FROM disclosure_positions WHERE fds_id = ? ORDER BY line_no", (fid,)))
        rows.append((key, yr, fid, filed, pos, col("A"), col("D"), col("E"), f"`{fname}` pp.{p0}-{p1}"))
    write_csv("commissioner_disclosures.csv", ["member", "year_of_service", "fds_id", "filed_on", "positions",
                                               "A_income_sources", "D_business_interests", "E_real_property",
                                               "file_pages"], rows)
    out.append("The commissioners' own statements (Section A: sources of income over $2,000; D: business "
               "organisations in which an interest was held; E: real property in New Jersey, by municipality):\n")
    out.append(table(["Member", "Year", "FDS no.", "Filed", "Positions listed", "A. Income sources",
                      "D. Business interests", "E. Property", "File"], rows))
    job = conn.execute("SELECT s.member_key, s.year_of_service, s.fds_id, s.file_name, i.page_number, "
                       "GROUP_CONCAT(i.public_name, '|') FROM disclosure_items i JOIN disclosure_statements s USING (fds_id) "
                       "WHERE s.member_key IS NOT NULL AND i.section = 'A' AND i.public_name IN ('Job', 'Landlord', 'Rental') "
                       "GROUP BY s.fds_id ORDER BY s.member_key, s.year_of_service").fetchall()
    if job:
        by_member: dict[str, list[str]] = {}
        for key, yr, fid, fn, pg, names in job:
            words = Counter(names.split("|"))
            by_member.setdefault(key, []).append(
                f"{yr} (FDS {fid}, `{fn}` p.{pg}: " + ", ".join(f"'{w}' ×{k}" if k > 1 else f"'{w}'"
                                                                 for w, k in words.items()) + ")")
        out.append("Where the form asks, in Section A, to \"List the name and address of each source of income, earned "
                   "and unearned, which you received in excess of $2,000\", some lines give a kind of income rather "
                   "than the source's name: " + "; ".join(f"{k}: " + ", ".join(v) for k, v in by_member.items())
                   + ". The statements show what was filed; whether the Local Finance Board accepted or questioned "
                   "any entry is not in these files.\n")
    # disclosed organisations that are payees or donors
    pay: dict[str, list] = {}
    for v, k, t, a, z in conn.execute("SELECT vendor, COUNT(*), SUM(amount), MIN(meeting_date), MAX(meeting_date) "
                                      "FROM payments GROUP BY vendor ORDER BY COUNT(*) DESC"):
        for key in org_keys(v or ""):
            g = pay.setdefault(key, [v, 0, 0.0, a, z])     # shown under its most frequent spelling
            g[1] += k; g[2] += t; g[3] = min(g[3], a); g[4] = max(g[4], z)
    donors: dict[str, list] = {}
    if _has(conn, "campaign_contributions"):
        for org, emp, m, d, amt in conn.execute(
                "SELECT CASE WHEN is_individual IN ('N', 0, '0') THEN contributor END, employer, member_key, "
                "contribution_date, amount FROM campaign_contributions"):
            for name, how in ((org, "organisation"), (emp, "donors' employer")):
                for key in org_keys(name or ""):
                    g = donors.setdefault(key, [name, how, 0, 0.0, set(), d or "", d or ""])
                    g[2] += 1; g[3] += amt or 0; g[4].add(m or "?")
                    if d:
                        g[5] = min(g[5] or d, d); g[6] = max(g[6], d)
    def board_record(name: str) -> str:
        """Agenda resolutions that name the organisation: its first two particular words, in order."""
        toks = [t for t in re.findall(r"[A-Za-z0-9]+", re.split(r"(?i)\s+d/?b/?a\s+", name)[0])
                if t.upper() not in _ORG_FILLER][:2]
        if not toks or (len(toks) == 1 and len(toks[0]) < 5):
            return ""
        rows_ = conn.execute("SELECT measure_id, meeting_date, description FROM agenda_items WHERE item_type = "
                             "'resolution' AND description LIKE ? GROUP BY measure_id ORDER BY meeting_date",
                             ("%" + "%".join(toks) + "%",)).fetchall()
        if not rows_:
            return ""
        first = rows_[0]
        return (f"{len(rows_)} agenda resolution{'s' if len(rows_) > 1 else ''}, {rows_[0][1]} to {rows_[-1][1]}; "
                f"first: {first[0]} '{cell(first[2], 110)}'")

    matches, seen_items = [], set()
    for name, sec, whose, fid, yr, key, pg, fname in conn.execute(
            "SELECT i.public_name, i.section, i.whose, s.fds_id, s.year_of_service, s.member_key, i.page_number, s.file_name "
            "FROM disclosure_items i JOIN disclosure_statements s USING (fds_id) WHERE i.section IN ('A','B','C','D') "
            "AND i.none_reported = 0 AND i.public_name NOT LIKE '[%' ORDER BY s.year_of_service, s.fds_id, i.section, i.line_no"):
        if _PUBLIC_BODY.search(name):
            continue
        keys = org_keys(name)
        p = next((pay[k] for k in keys if k in pay), None)
        d = next((donors[k] for k in keys if k in donors), None)
        if not (p or d) or (fid, sec, name.upper()) in seen_items:
            continue
        seen_items.add((fid, sec, name.upper()))
        pos = "; ".join(f"{a}: {x}" if a.strip() else x for x, a in conn.execute(
            "SELECT position, agency FROM disclosure_positions WHERE fds_id = ? ORDER BY line_no", (fid,)))
        who = key if key else "(not a commissioner)"
        matches.append((name, _SECTION_NAMES.get(sec, sec), whose, who, pos, yr, fid, f"`{fname}` p.{pg}",
                        f"'{p[0]}': {p[1]} lines, ${p[2]:,.2f}, {p[3]} to {p[4]}" if p else "",
                        f"as {d[1]} ('{d[0]}'): {d[2]} contribution{'s' if d[2] != 1 else ''}, ${d[3]:,.2f}, to "
                        f"{', '.join(sorted(d[4]))}, {d[5]} to {d[6]}" if d else "", board_record(name)))
    write_csv("disclosure_matches.csv", ["organisation_disclosed", "section", "self_spouse", "commissioner",
                                         "filer_positions", "year", "fds_id", "file_page", "township_payee",
                                         "campaign_donors", "board_resolutions"], matches)
    out.append(f"\nOrganisations named on any of the Nutley statements (other than governments and public bodies) "
               f"that also appear as a Township payee on the bill lists, or as a campaign donor or donors' employer in "
               f"the ELEC file: **{len(matches)}**. These are name matches (punctuation, 'LLC', 'Inc.' and a plural "
               f"'s' ignored); filers other than commissioners are shown by "
               f"position, not name, and donors are never named.\n")
    out.append(table(["Organisation (as disclosed)", "Section", "Self/Spouse", "Commissioner", "Filer's positions",
                      "Year", "FDS no.", "File", "Township payee", "Campaign donors", "Named in agenda resolutions"],
                     matches))
    out.append("A firm a board's attorney, engineer or purchasing agent works through is paid by the Township under that "
               "appointment, which the agenda column shows where the agendas name it (for example the Qualified "
               "Purchasing Agent's contract with Dynamic Municipal Consulting, LLC). A match with no such entry is "
               "one to check in the Clerk's contract files.\n")
    return "\n".join(out)


def offices_timeline(conn: sqlite3.Connection) -> str:
    out = ["## 3. Mayors and department directors\n",
           "Under the commission form (N.J.S.A. 40:72-6, quoted in section 10) the Board chooses its Mayor "
           "and assigns each member a department at its first meeting after the May election.\n"]
    rows = conn.execute("SELECT office, person, start_date, end_date, source_file, page_number, quote FROM "
                        "member_offices ORDER BY office != 'Mayor', office, start_date").fetchall()
    seen: set = set()
    keep = []
    for r in rows:
        k = (r[0], r[1], r[2])
        if k not in seen:
            seen.add(k)
            keep.append((r[0], r[1], r[2], r[3] or "present", f"\"{cell(r[6], 150)}\"", cite(r[4], r[5])))
    out.append(table(["Office", "Person", "From", "To", "Record says", "Source"], keep))
    return "\n".join(out) + audit_offices(conn) + township_roster_section(conn)


def voting(conn: sqlite3.Connection) -> str:
    out = ["## 4. How the Board votes\n"]
    rc = conn.execute(
        "SELECT source_file, meeting_date, measure_id, roll_call_seq, MIN(measure_summary), vote_basis, "
        "MIN(page_number), SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT'), "
        "group_concat(commissioner || '=' || vote) FROM votes GROUP BY source_file, meeting_date, measure_id, "
        "roll_call_seq").fetchall()
    total = len(rc)
    with_nay = [r for r in rc if r[8]]
    with_abs = [r for r in rc if r[9]]
    unanimous = sum(1 for r in rc if not r[8] and not r[9])
    out.append(f"- Roll calls in the ledger: **{total:,}**. Every member present voted AYE in **{unanimous:,}** "
               f"(**{100 * unanimous / max(1, total):.1f}%**).\n- Roll calls with at least one NAY: "
               f"**{len(with_nay)}**. Roll calls with at least one ABSTAIN: **{len(with_abs)}**.\n")
    yr: dict[str, Counter] = defaultdict(Counter)
    for r in rc:
        y = yr[(r[1] or "?")[:4]]
        y["roll calls"] += 1
        y["NAY"] += bool(r[8])
        y["ABSTAIN"] += bool(r[9])
    out.append(table(["Year", "Roll calls", "with a NAY", "with an ABSTAIN"],
                     [(y, c["roll calls"], c["NAY"], c["ABSTAIN"]) for y, c in sorted(yr.items())]))
    out.append("\n### Every roll call with a NAY vote\n")
    split_rows = []
    for src, md, mid, seq, summ, basis, page, a, n, ab, absn, who in sorted(with_nay, key=lambda r: r[1] or ""):
        by: dict[str, list[str]] = defaultdict(list)
        for pair in who.split(","):
            name, vote = pair.split("=")
            by[vote].append(name)
        seated = roster_on(dt.date.fromisoformat(md)) if md else set()
        missing = sorted(seated - {n for names in by.values() for n in names})
        split_rows.append((md, mid, cell(label(conn, mid, summ), 150), ", ".join(sorted(by["AYE"])),
                           ", ".join(sorted(by["NAY"])), ", ".join(sorted(by["ABSTAIN"])), ", ".join(sorted(by["ABSENT"])),
                           ", ".join(missing), basis, cite(src, page)))
    out.append("A name under *Not read* means that member's response on this roll call was not captured, so the "
               "roll call is incomplete: the full tally cannot be stated from the ledger (see `vote_exceptions`).\n")
    out.append(table(["Date", "Measure", "Summary", "AYE", "NAY", "ABSTAIN", "ABSENT", "Not read", "Read from",
                      "Source"], split_rows))
    write_csv("split_votes.csv", ["date", "measure", "summary", "aye", "nay", "abstain", "absent", "not_read", "basis",
                                  "source"], split_rows)
    changed = conn.execute(
        "SELECT meeting_date, measure_id, commissioner, reason, raw_text, source_file, page_number FROM vote_exceptions "
        "WHERE reason IN ('vote_corrected', 'superseded_by_revote') ORDER BY meeting_date, measure_id, reason, "
        "commissioner").fetchall()
    out.append(reasons_given(conn))
    out.append(part_refusals(conn))
    out.append("\n### Answers changed during a roll call\n")
    out.append("A member who answered and then, queried by the clerk or catching the slip, answered differently is "
               "recorded with the second answer (*corrected*). When the Board took a roll call again (*revote*), the "
               "revote is the vote and the first answers are shown here, word for word. Neither kind is counted twice.\n")
    out.append(table(["Date", "Measure", "Member", "Kind", "What was said", "Source"], [
        (md, mid, who, "corrected" if why == "vote_corrected" else "first roll call, retaken", f"\"{cell(raw, 140)}\"",
         cite(src, pg)) for md, mid, who, why, raw, src, pg in changed]))
    return "\n".join(out)


_BOND = re.compile(r"\bBOND\s+ORDINANCE\b|AUTHORIZ\w*\s+(?:THE\s+)?ISSUANCE\s+OF\s+(?:\$\s?[\d,.]+\s+)?"
                   r"(?:(?:GENERAL\s+IMPROVEMENT|WATER|SEWER|UTILITY|SCHOOL|REFUNDING)\s+)?(?:BONDS|NOTES)\b", re.I)



def reasons_given(conn: sqlite3.Connection) -> str:
    """Section 4: every abstention and vote against for which the record prints a reason."""
    if not _has(conn, "vote_words"):
        return ""
    cast = conn.execute("SELECT DISTINCT meeting_date, measure_id, commissioner, vote FROM votes WHERE vote IN ('ABSTAIN', 'NAY') "
                        "AND COALESCE(action, '') <> 'superseded' ORDER BY meeting_date, measure_id, commissioner").fetchall()
    summ = {(r[0], r[1]): r[2] for r in conn.execute("SELECT meeting_date, measure_id, measure_summary FROM votes WHERE vote IN "
                                                     "('ABSTAIN', 'NAY')")}
    rows = []
    for day, mid, who, vote in cast:
        words = vote_words(conn, who, day, mid, limit=420, only_why=True)
        if words:
            rows.append((day, mid, cell(label(conn, mid, summ.get((day, mid), "")), 110), who, vote, words))
    if not rows:
        return ""
    write_csv("reasons_for_votes.csv", ["date", "measure", "summary", "member", "vote", "words"], rows)
    return ("\n### Reasons on record for abstaining or voting against\n\n"
            f"Of the **{len(cast)}** abstentions and votes against in the ledger, the records online print a reason, or somebody "
            f"telling the member to abstain, for **{len(rows)}**. For the others the record has only the answer. The words are the "
            "speaker's; whether a member had to abstain is not something this report decides.\n\n"
            + table(["Date", "Measure", "Summary", "Member", "Vote", "Words on the record"], rows) + "\n")


def part_refusals(conn: sqlite3.Connection) -> str:
    """Section 4: a member who voted for a list but against one thing on it ('Yes, on all but Purchase Order 1300. I vote no
    on that.'). Those answers count as AYE on the list, so the NAY table does not show them."""
    rows = conn.execute("SELECT meeting_date, measure_id, commissioner, raw_text, source_file, page_number FROM vote_exceptions "
                        "WHERE reason = 'partial_nay' ORDER BY meeting_date, page_number, id").fetchall()
    if not rows:
        return ""
    out = ["\n### Votes against one item of a list\n",
           "On these roll calls a member voted for a list and against one item on it. The ledger counts the vote on the list "
           "(AYE), so they are not in the table above.\n",
           table(["Date", "Measure", "Member", "What the member said", "Source"],
                 [(d, m, w, f"\"{cell(t, 300)}\"", cite(s, p)) for d, m, w, t, s, p in rows])]
    bar = page_quote(conn, "2017-06-26_minutes_Minutes_3d292c.pdf", 32, "Huddle Sports Bar & Grill,", "I move the Resolution.")
    if bar and any(r[1] == "RES 140-17" for r in rows):
        out.append(f"\n- **June 20, 2017, one bar's liquor licence.** The other licences were renewed by Resolution 140-17. The Board "
                   f"renewed this one six days later by Resolution 148-17, {_roll_call(conn, '2017-06-26', 'RES 148-17')}: \"{cell(bar, 200)}\" "
                   f"({cite('2017-06-26_minutes_Minutes_3d292c.pdf', 32)}).")
    src = "2018-09-18_minutes_Minutes_e50ccc.pdf"
    said = page_quote(conn, src, 15, "COMMISSIONER EVANS: It's not for anything.", "voted down by the board.")
    why = page_quote(conn, src, 17, "it's a worthwhile class, but I do not", "I say that respectfully.")
    course = page_quote(conn, src, 16, "COMMISSIONER EVANS: The training was", "valid and necessary for them to do.")
    if said and why and course:
        out.append(f"- **September 18, 2018, a $2,500.00 course at Rutgers (P.O. 18-01934).** Three members refused the item, so it "
                   f"was not paid: \"{cell(said, 200)}\" ({cite(src, 15)}). Commissioner Evans had put it forward: \"{cell(course, 330)}\" "
                   f"({cite(src, 16)}). Commissioner Tucci: \"{cell(why, 260)}\" ({cite(src, 17)}).")
    return "\n".join(out) + "\n"


def adoption_notices(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """What the Clerk's notices of final adoption say, by ordinance number: (meeting date, words for the status). The
    notices print each member's vote; a few are the adopted ordinance itself with its Record of Vote."""
    out: dict[str, tuple[str, str]] = {}
    if not _has(conn, "ordinance_notices"):
        return out
    for no, day, votes, pg, src, note in conn.execute(
            "SELECT ord_no, meeting_date, votes, COALESCE(vote_page, page_number), source_file, note FROM ordinance_notices "
            "WHERE step = 'adoption' AND meeting_date IS NOT NULL ORDER BY bound DESC, source_file"):
        tally = Counter(v.split()[-1] for v in votes.split(", ") if v)
        said = ", ".join(f"{k} {tally[k]}" for k in ("AYE", "NAY", "ABSTAIN", "ABSENT") if tally[k])
        unsigned = "; its certification is unsigned" if "unsigned" in note else ""
        how = "the adopted copy the Clerk posted as its notice" if note.startswith("The adopted ordinance itself") else "the Clerk's notice"
        out[no] = (day, f"adopted on {day} by {how} ({said}{unsigned}): {cite(src, pg)}" if said else
                   f"advertised by the Clerk as adopted on {day} (the notice prints no vote): {cite(src, pg)}")
    return out


def ordinance_rows(conn: sqlite3.Connection) -> list[dict]:
    cp = dict(conn.execute("SELECT source_file, same_as FROM document_copies")) if copies(conn) else {}
    heads: dict[str, list] = defaultdict(list)
    for r in conn.execute("SELECT ord_no, source_file, page_number, file_kind, introduced_by, introduced_on, "
                          "public_hearing, adopted_on, title, header_text FROM ordinance_headers"):
        heads[r[0]].append(r)
    votes: dict[str, list] = defaultdict(list)
    for r in conn.execute("SELECT measure_id, meeting_date, action, vote_basis, source_file, MIN(page_number), "
                          "SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT') FROM votes "
                          "WHERE measure_id LIKE 'ORD %' GROUP BY measure_id, meeting_date, action, source_file, "
                          "roll_call_seq"):
        votes[r[0][4:]].append(r)
    out = []
    by_notice = adoption_notices(conn)
    for no in sorted(set(heads) | set(votes), key=lambda x: int(re.sub(r"\D", "", x) or 0)):
        hs = sorted(heads.get(no, []), key=lambda h: (h[5] or "", h[1]))
        title = next((h[8] for h in hs if h[8]), "")
        intro = sorted({h[5] for h in hs if h[5]})
        by = next((h[4] for h in hs if h[4]), "")
        adopt_heads = [h for h in hs if h[3] == "adopt"]
        explicit = sorted({d.isoformat() for h in adopt_heads if (d := ordinance_adopted_date(h[9] or ""))})
        # the ordinance printed inside the minutes with its own ADOPTED line ('ADOPTED NOVEMBER9,2010', 2010-2015)
        minutes_adopted = sorted({h[7] for h in hs if h[3] == "minutes" and h[7]})
        posted = sorted({h[7] for h in adopt_heads if h[7]})
        adopt_votes = [v for v in votes.get(no, []) if v[2] == "adoption"]
        intro_votes = [v for v in votes.get(no, []) if v[2] == "introduction"]
        bond = bool(_BOND.search(title or ""))
        need = 4 if bond else 3
        passed = [v for v in adopt_votes if v[6] >= need]
        # a roll call is complete when every member seated that day has a recorded response
        complete = [v for v in adopt_votes if v[1] and sum(v[6:10]) >= len(roster_on(dt.date.fromisoformat(v[1])))]
        # an introduction every member answered and more voted no than aye (Ordinance 3223, the police table of
        # organization, 2012-11-20: 'three no's, two yeses')
        intro_down = [v for v in intro_votes if v[1] and v[7] > v[6]
                      and sum(v[6:10]) >= len(roster_on(dt.date.fromisoformat(v[1])))]
        if passed and all(v[3] == "legal_notice" for v in passed) and no in by_notice:
            status = by_notice[no][1]
        elif passed:
            status = "adopted: roll call recorded"
        elif complete:
            status = "adoption roll call recorded with fewer than the required AYE votes (see tally)"
        elif adopt_votes:
            status = "adoption roll call only partly captured; the outcome is not stated in the ledger"
        elif explicit:
            status = "adopt copy states the adoption date; no roll call online"
        elif minutes_adopted:
            status = "its copy printed in the minutes states the adoption date; no roll call online"
        elif posted:
            status = "posted as an adoption copy; no roll call online"
        elif intro_votes and len(intro_down) == len(intro_votes):
            status = "introduction voted down on its recorded roll call (see tally)"
        else:
            status = "introduction only in the online record"
        if not adopt_votes and no in by_notice:
            status = by_notice[no][1]
        same = [f"{h[1]} repeats {cp[h[1]]}" for h in adopt_heads if h[1] in cp]
        if same and status.startswith("posted as an adoption copy") and len(same) == len(adopt_heads):
            status = "posted as an adoption copy that repeats the introduction file; no roll call online"
        out.append({
            "ord_no": no, "title": flat(title), "bond": bond, "introduced_by": flat(by), "introduced_on": "; ".join(intro),
            "intro_vote": "; ".join(f"{v[1]} AYE {v[6]} NAY {v[7]} ABST {v[8]} ABS {v[9]} [{v[3]}] {v[4]} p.{v[5]}"
                                    for v in intro_votes),
            # an introduction copy, or the ordinance as printed in the minutes of the meeting that introduced it
            "hearing_scheduled": "; ".join(sorted({h[6] for h in hs if h[6] and (
                h[3] == 'intro' or (h[3] == 'minutes' and h[1][:10] == (h[5] or '')))})),
            "adopted_explicit": "; ".join(sorted(set(explicit) | set(minutes_adopted))),
            "adopt_copy_date": "; ".join(posted),
            "adoption_vote": "; ".join(f"{v[1]} AYE {v[6]} NAY {v[7]} ABST {v[8]} ABS {v[9]} [{v[3]}] {v[4]} p.{v[5]}"
                                       for v in adopt_votes),
            "status": status, "adopt_copy_repeats_intro": "; ".join(same),
            "files": "; ".join(f"{h[1]} p.{h[2]}" for h in hs)})
    return out


def pulled_minutes_ordinances(conn: sqlite3.Connection) -> list[tuple[str, str, int, str]]:
    """(ord_no, source_file, page, words) for each ordinance header the minutes print under 'PULLED' or 'NOT
    INTRODUCED' (2012-2013), each file once."""
    from boc_ordinances import pulled_ordinances
    copies_ = {r[0] for r in conn.execute("SELECT source_file FROM document_copies")} if copies(conn) else set()
    out = []
    for src, pg, text in conn.execute(
            "SELECT p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f USING (source_file) "
            "WHERE f.document_type = 'minutes' AND (p.text LIKE '%PULLED%' OR p.text LIKE '%NOT INTRODUCED%' "
            f"OR p.text LIKE '%Pulled%' OR p.text LIKE '%Not Introduced%') AND {OWN_PAGE} ORDER BY p.source_file, p.page_number"):
        if src not in copies_:
            out += [(no, src, page, words) for no, page, words in pulled_ordinances([PageText(page_number=pg, text=text)])]
    return out


def ordinances(conn: sqlite3.Connection, since: str) -> str:
    rows = ordinance_rows(conn)
    cols = list(rows[0].keys()) if rows else []
    write_csv("ordinances.csv", cols, [[r[c] for c in cols] for r in rows])
    st = Counter(r["status"] for r in rows)
    out = ["## 5. Ordinances\n",
           f"Ordinance numbers in the record: **{len(rows)}** (all of them, with titles, dates, sponsors, roll calls "
           f"and files, are in `reports/ordinances.csv`). Bond ordinances: **{sum(r['bond'] for r in rows)}**.\n",
           table(["Status in the online record", "Ordinances"], st.most_common()),
           "\nWhere no minutes or signed form of the vote is online but the Clerk's notice of final adoption prints the roll call, the "
           "status gives the notice's tally, and those votes are in the ledger marked `legal_notice`. "
           "An *adoption copy* is the file the Township posts under the adoption meeting. "
           f"**{sum(1 for r in rows if r['adopt_copy_repeats_intro'])}** adoption copies repeat the introduction "
           "copy word for word, so the copy alone does not show that the ordinance passed; a roll call does. "
           "Bond ordinances need 4 of 5 votes (N.J.S.A. 40A:2-17(b), section 10); others need a majority.\n",
           ]
    printed = sorted({r[0] for r in conn.execute("SELECT ord_no FROM ordinance_headers WHERE file_kind = 'minutes'")})
    if printed:
        out.append(f"\nFor 2010–2015, before the Township posted ordinance files, **{len(printed)}** ordinances "
                   "(Nos. " + f"{printed[0]}–{printed[-1]}" + ") take their sponsor, dates and title from the full "
                   "text printed in the minutes (`ordinance_headers.file_kind = 'minutes'`). A hearing date printed "
                   "there is the one scheduled, unless the copy also says ADOPTED.\n")
    pulled = pulled_minutes_ordinances(conn)
    if pulled:
        out.append("\n### Ordinances the minutes print as pulled or not introduced\n")
        out.append("The clerk printed each in full with its planned dates, marked as not introduced that night; "
                   "those dates are not entered as an introduction. Where the minutes also record a roll call on the "
                   "introduction that night, the last column gives it: *not introduced* then means the motion "
                   "failed.\n")

        def night_tally(no: str, src: str) -> str:
            md = conn.execute("SELECT meeting_date FROM processed_files WHERE source_file = ?", (src,)).fetchone()
            got = conn.execute("SELECT commissioner, vote, MIN(page_number) FROM votes WHERE measure_id = ? AND "
                               "meeting_date = ? AND action = 'introduction' GROUP BY commissioner",
                               (f"ORD {no}", md[0] if md else "")).fetchall()
            if not got:
                return "none recorded"
            ayes = sorted(c.title() for c, v, _ in got if v == "AYE")
            nays = sorted(c.title() for c, v, _ in got if v == "NAY")
            return (f"{len(ayes)}–{len(nays)} (aye: {', '.join(ayes) or 'none'}; nay: {', '.join(nays) or 'none'}), "
                    f"p.{min(p for _, _, p in got)}")
        out.append(table(["No.", "Words printed", "Source", "Roll call on the introduction that night"],
                         [(no, f"\"{cell(words, 160)}\"", cite(src, pg), night_tally(no, src))
                          for no, src, pg, words in pulled]))
    out.append(f"\n### Ordinances introduced or scheduled on or after {since}\n")
    recent = [r for r in rows if max(r["introduced_on"].split("; ") + [r["adopt_copy_date"] or ""]) >= since]
    out.append(table(["No.", "Title", "Introduced", "By", "Hearing (intro copy)", "Adoption evidence", "Status"],
                     [(r["ord_no"], cell(r["title"], 110), r["introduced_on"], cell(r["introduced_by"], 40),
                       r["hearing_scheduled"], cell(r["adoption_vote"] or r["adopted_explicit"] or r["adopt_copy_date"], 90),
                       r["status"]) for r in recent]))
    return "\n".join(out)


_PAY = re.compile(r"^(Mayor(?: and Director of [A-Za-z ]+)?|Director of (?:Public Affairs|Revenue (?:and|&) Finance|"
                  r"Public Safety|Public Works|Parks (?:and|&) Public Property))\s+(\$[\d,]+\.\d\d)\s+(\$[\d,]+\.\d\d)")
_NONFAIR = re.compile(r"non[- ]?fair", re.I)
_VENDOR = re.compile(r"(?i)contract\s+(?:to|with)\s+(?:the\s+)?(?:law\s+firm\s+of\s+)?(.+?)(?:\s*/|\s+for\s|\s*,\s*(?:for|to)\b|\s*\(|$)")
_AMOUNT = re.compile(r"\$\s?([\d,]+(?:\.\d{2})?)")
_TOPICS = (("Contract negotiations", r"contract|negotiat|collective|bargain|union|PBA|FMBA"),
           ("Litigation", r"litigation|lawsuit|v\.|vs\.|court|claim"),
           ("Personnel", r"personnel|employee|employment|appointment|disciplin"),
           ("Attorney-client privilege", r"attorney|client|privilege|legal advice"),
           ("Real property", r"real property|real estate|acquisition|lease|purchase of property|land"),
           ("Public safety", r"public safety|safety and property|security"),
           ("Tax matters", r"tax appeal|tax"))
_CLOSED = re.compile(r"(?i)(?:move|go|proceed|adjourn)\s+into\s+(?:a\s+)?(?:closed\s+)?(?:executive\s+)?(?:closed\s+)?"
                     r"session\s+(?:in\s+order\s+)?(?:to\s+discuss|for\s+the\s+purpose\s+of\s+discussing|regarding|"
                     r"concerning)\s*:?\s*(.{5,400}?)(?:BE\s+IT\s+FURTHER\s+RESOLVED|FURTHER\s+RESOLVED|$)")


def _vendor(desc: str) -> str:
    m = _VENDOR.search(desc)
    v = m.group(1) if m else ""
    v = re.split(r"(?i),|/|\d|\s+located\b|\s+with\s+offices\b|\s+of\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?,?\s+(?:NJ|N\.J\.|New\s+Jersey)\b",
                 v)[0]
    v = re.sub(r"(?i)^(?:the\s+)?(?:law\s+)?firm\s+of\s+", "", v.strip())
    v = re.sub(r"(?i)\b(?:inc|llc|l\.l\.c|p\.c|pc|llp|pa|p\.a|co|corp|company|esq)\b\.?", "", v)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9& ]", "", v.lower())).strip(" &")[:60]


def money(conn: sqlite3.Connection) -> str:
    out = ["## 6. Money, contracts and interests: what the record shows\n",
           "This section lists documented facts that bear on incentives: the members' own pay, contracts "
           "awarded without public bidding, tax agreements with developers, and what the Board discusses in "
           "closed session. Campaign contributions come from the ELEC files the user supplied, not from Township records (6.8).\n",
           "### 6.1 The commissioners' own pay (salary ordinances)\n",
           "N.J.S.A. 40:73-6: \"The salary or compensation of all officers and employees of the municipality shall "
           "be fixed by the board of commissioners\". The salary ordinances list the members' own posts:\n"]
    rows = []
    for no, src, adopted in conn.execute(
            "SELECT ord_no, source_file, adopted_on FROM ordinance_headers WHERE title LIKE '%salar%' AND "
            "file_kind = 'adopt' ORDER BY adopted_on"):
        lines = []
        for pg, text in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number",
                                     (src,)):
            for ln in text.splitlines():
                m = _PAY.match(ln.strip())
                if m:
                    lines.append(f"{m.group(1)} {m.group(2)} (p.{pg})")
        if lines:
            rows.append((f"ORD {no}", adopted, "; ".join(lines), f"`{src}`"))
    out.append(table(["Ordinance", "Adoption copy date", "Lines for the members' own posts (min = max)", "File"], rows))
    out.append("\nThe column headings in these ordinances are \"BASE SALARY MINIMUM\" and \"BASE SALARY MAXIMUM\"; "
               "the ordinances quoted do not state a pay period for these lines.\n")

    cp = copies(conn)
    items = [r for r in conn.execute(
        "SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
        "WHERE description LIKE '%fair and%' OR description LIKE '%non fair%' OR description LIKE '%non-fair%' "
        "ORDER BY meeting_date") if _NONFAIR.search(r[2]) and r[3] not in cp]
    tallies = {(r[0], r[1]): r[2:] for r in conn.execute(
        "SELECT meeting_date, measure_id, SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT')"
        " FROM votes GROUP BY 1, 2")}
    seen: set = set()
    full = []
    for md, mid, desc, src, page in items:
        if (md, mid) in seen:
            continue
        seen.add((md, mid))
        amt = _AMOUNT.search(desc)
        t = tallies.get((md, mid))
        full.append((md, mid, _vendor(desc), amt.group(1) if amt else "", mask_people(flat(desc)),
                     f"AYE {t[0]} NAY {t[1]} ABST {t[2]} ABS {t[3]}" if t else "no roll call online",
                     f"{src} p.{page}"))
    write_csv("non_fair_and_open_contracts.csv",
              ["date", "measure", "vendor", "stated_amount", "agenda_text", "vote", "source"], full)
    by_v: dict[str, list] = defaultdict(list)
    for r in full:
        if r[2]:
            by_v[r[2]].append(r)
    out.append(f"\n### 6.2 Contracts awarded without public bidding (\"non-fair and open\")\n\n"
               f"Agenda items describing a non-fair-and-open award: **{len(full)}** "
               f"({full[0][0] if full else ''} to {full[-1][0] if full else ''}); all are in "
               "`reports/non_fair_and_open_contracts.csv` with the vote on each. N.J.S.A. 19:44A-20.5 (section 10) "
               "bars such a contract above $17,500 with a business that made a reportable contribution to a "
               "sitting member's candidate committee in the preceding year. Vendors named most often:\n")
    def total(rs: list) -> str:
        s = 0.0
        for r in rs:
            try:
                s += float(r[3].replace(",", "")) if r[3] else 0
            except ValueError:
                pass
        return f"${s:,.0f}"
    top = sorted(by_v.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:25]
    out.append(table(["Vendor (as written on the agenda)", "Awards", "Years", "Sum of amounts stated on the agenda",
                      "Latest item"],
                     [(v, len(rs), f"{rs[0][0][:4]}–{rs[-1][0][:4]}", total(rs), f"{rs[-1][0]} {rs[-1][1]}: "
                       f"{cell(rs[-1][4], 90)}") for v, rs in top]))
    out.append("\nAmounts are the figures printed in agenda descriptions (usually \"not to exceed\" caps), not "
               "payments.\n")

    out.append("### 6.3 Tax agreements and redevelopment plans (ordinances)\n")
    rows = [r for r in ordinance_rows(conn) if re.search(
        r"(?i)financial agreement|payment in lieu|PILOT|urban renewal|tax exemption|redevelopment plan|"
        r"redevelopment area|special assessment", r["title"])]
    out.append(table(["No.", "Title", "Introduced", "Status", "Adoption evidence"],
                     [(r["ord_no"], cell(r["title"], 150), r["introduced_on"], r["status"],
                       cell(r["adoption_vote"] or r["adopted_explicit"] or r["adopt_copy_date"], 80)) for r in rows]))

    out.append("\n### 6.4 State financial oversight: Transitional Aid agreements\n")
    out.append(table(["Date", "Measure", "Agenda text", "Source"], [
        (r[0], r[1], cell(r[2], 200), cite(r[3], r[4])) for r in conn.execute(
            "SELECT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
            "WHERE description LIKE '%transitional aid%' ORDER BY meeting_date") if r[3] not in cp]))
    q = conn.execute("SELECT source_file, page_number, text FROM pages WHERE source_file LIKE '2014-05-20_minutes%' "
                     "AND text LIKE '%transitional aid%'").fetchone()
    if q:
        m = re.search(r"[^.]{0,120}transitional aid[^.]{0,160}\.", flat(q[2]), re.I)
        if m:
            out.append(f"\nWhy, in the Board's words (2014): \"{cell(m.group(0), 300)}\" ({cite(q[0], q[1])})\n")

    out.append("\n### 6.5 Closed (executive) sessions and the topics the Board gave for them\n")
    found: list[tuple] = []
    seen_s: set = set()
    for src, pg, md, text in conn.execute(
            "SELECT p.source_file, p.page_number, f.meeting_date, p.text FROM pages p JOIN processed_files f "
            "USING (source_file) WHERE p.text LIKE '%session%' AND (p.text LIKE '%closed%' OR p.text LIKE '%executive%') "
            # the Board's own closed sessions only: the other boards' minutes record their executive sessions too
            f"AND f.document_type NOT IN {NOT_BOARD_SQL} AND {OWN_PAGE}"):
        if src in cp:
            continue
        for m in _CLOSED.finditer(flat(text)):
            topic = m.group(1).strip(" ;,.")
            key = (md, topic[:60].lower())
            if key in seen_s:
                continue
            seen_s.add(key)
            cats = [name for name, pat in _TOPICS if re.search(pat, topic, re.I)] or ["Other"]
            found.append((md, "; ".join(cats), cell(topic, 220), f"{src} p.{pg}"))
    found.sort()
    write_csv("closed_sessions.csv", ["date", "topic_category", "stated_topic", "source"], found)
    dates_by_year: dict[str, set] = defaultdict(set)
    cat_dates: dict[str, set] = defaultdict(set)
    for md, cats, _, _ in found:
        dates_by_year[(md or "?")[:4]].add(md)
        for c in cats.split("; "):
            cat_dates[c].add(md)
    out.append(f"Meeting dates with a recorded motion or resolution to go into closed session: "
               f"**{len({f[0] for f in found})}**. Each stated topic, with its page, is in `reports/closed_sessions.csv`. "
               "N.J.S.A. 10:4-12(b) lists the only topics that may be discussed in private; 10:4-13 requires the "
               "resolution to say when the discussion can be made public.\n")
    out.append(table(["Year", "Dates with a closed session"], [(y, len(d)) for y, d in sorted(dates_by_year.items())]))
    out.append("\n" + table(["Topic given", "Meeting dates"], sorted(((c, len(d)) for c, d in cat_dates.items()),
                                                                       key=lambda x: -x[1])))
    out.append(payments_section(conn))
    out.append(campaign_section(conn))
    out.append(contributions_section(conn))
    out.append(audits_section(conn))
    out.append(legal_section(conn))
    out.append(levy_section(conn))
    out.append(member_payments_section(conn))
    out.append(disclosures_section(conn))
    out.append(news_section(conn))
    out.append(planning_board_section(conn))
    out.append(other_boards_section(conn))
    out.append(bios_section(conn))
    out.append(sellers_section(conn))
    return "\n".join(out)


def sellers_section(conn: sqlite3.Connection) -> str:
    """6.18: the short answer of the separate report on who sells to whom (``report_business``)."""
    if not _has(conn, "property_deals") or not conn.execute("SELECT 1 FROM property_deals LIMIT 1").fetchone():
        return ""
    from report_business import FILE, points              # that module imports this one
    rows = readonly_conn()
    rows.row_factory = sqlite3.Row
    try:
        text = points(rows)
    finally:
        rows.close()
    return ("\n### 6.18 Who sells to whom, and who owns the businesses\n\n"
            f"The full account is a report of its own, [{FILE}]({FILE}), with every deed, owner, payment total and vote cited. "
            "The section numbers below are that report's. Owners and officers are named only in the role a public record gives "
            "them.\n\n" + text
            + "\n\nAppointments, recurring firms, members' votes on firms they had ties to, and the evidence for and against an "
              "\"inner circle\" are in [connections.md](connections.md).\n")


def _seated(conn: sqlite3.Connection) -> dict[str, tuple[str | None, str | None]]:
    """First and last day on the Board per member, as the Township's records show (None: before 2008 / serving)."""
    out: dict[str, tuple[str | None, str | None]] = {}
    for key, starts, ends, open_start, open_end in conn.execute(
            "SELECT member_key, MIN(start_date), MAX(end_date), SUM(start_date IS NULL), SUM(end_date IS NULL) "
            "FROM member_terms GROUP BY member_key, person"):
        out[f"{key}"] = (None if open_start else starts, None if open_end else ends)
    return out


def _seated_by_person(conn: sqlite3.Connection) -> dict[str, tuple[str | None, str | None]]:
    """As _seated, by full name: two members share the key SCARPELLI (Peter C. before 2008, Joseph P. after)."""
    return {person: (None if open_start else starts, None if open_end else ends)
            for person, starts, ends, open_start, open_end in conn.execute(
                "SELECT person, MIN(start_date), MAX(end_date), SUM(start_date IS NULL), SUM(end_date IS NULL) "
                "FROM member_terms GROUP BY person")}


def campaign_section(conn: sqlite3.Connection) -> str:
    """6.7: the ELEC summaries from the user's document, checked against who sat on the Board."""
    out = ["\n### 6.7 Campaign finance (outside record supplied by the user)\n"]
    if not conn.execute("SELECT name FROM sqlite_master WHERE name = 'campaign_finance'").fetchone() or \
            not conn.execute("SELECT 1 FROM campaign_finance LIMIT 1").fetchone():
        return "\n".join(out + ["No campaign-finance document has been imported (`python boc_campaign.py --import`).\n"])
    src = conn.execute("SELECT DISTINCT source_file FROM campaign_finance").fetchall()
    out.append("These figures come from a Word document the user supplied (" + ", ".join(f"`{s}`" for (s,) in src) +
               "), a compilation of NJ ELEC's online summary tables. It is **not a Township record** and has not "
               "been checked against ELEC, whose website refuses automated access. ELEC's summary shows $0.00 for "
               "many older or paper filings, so a zero is not proof that no money was raised. The document lists "
               "no individual donors; the itemized contributions in 6.8 do.\n")
    rows = conn.execute(
        "SELECT member_key, person, election_year, election, jurisdiction, office, party, elec_eid, total_contributions, "
        "total_expenses, filings, first_filing, last_filing, source_file, page_number, quote FROM campaign_finance "
        "ORDER BY member_key, election_year DESC, election").fetchall()
    write_csv("campaign_finance.csv", ["member_key", "person", "election_year", "election", "jurisdiction", "office",
                                       "party", "elec_eid", "total_contributions", "total_expenses", "filings",
                                       "first_filing", "last_filing", "source_file", "section", "quote"], rows)
    seated, by_person = _seated(conn), _seated_by_person(conn)
    table_rows = []
    for (key, person, year, election, jur, office, party, eid, c, e, n, first, last, sf, pg, _q) in rows:
        if jur == "Nutley Town" and "May" in election:
            start, end = by_person.get(person) or seated.get(key, ("?", "?"))
            if year < 2008:
                board = "before the online record (2008)"
            elif year > dt.date.today().year:
                board = "election not yet held"
            elif (start is None or start <= f"{year}-05-31") and (end is None or end > f"{year}-05-31"):
                board = "on the Board after this election"
            else:
                board = "not on the Board after this election"
        else:
            board = f"{jur} race"
        table_rows.append((person, election, f"{jur}, {office}, {party}", eid, f"{c:,.2f}" if c is not None else "",
                           f"{e:,.2f}" if e is not None else "", n, f"{first or ''} to {last or ''}", board,
                           f"{sf} sect. {pg}"))
    out.append(table(["Member", "Election", "Race", "ELEC id", "Contributions ($)", "Expenses ($)", "Reports",
                      "Reports received", "Township records", "Source"], table_rows))
    tot = conn.execute("SELECT person, SUM(total_contributions), SUM(total_expenses), COUNT(*) FROM campaign_finance "
                       "GROUP BY member_key ORDER BY SUM(total_contributions) DESC").fetchall()
    out.append("\nTotals per member (the document's own summary table gives the same sums):\n")
    out.append(table(["Member", "Elections", "Contributions ($)", "Expenses ($)"],
                     [(p, n, f"{c:,.2f}", f"{e:,.2f}") for p, c, e, n in tot]))
    gaps = [(p, el, f"{c:,.2f}", f"{e:,.2f}") for (_, p, _, el, _, _, _, _, c, e, *_r) in rows
            if c is not None and e is not None and e > c]
    out.append(f"\nIn **{len(gaps)}** of {len(rows)} elections the reported expenses exceed the reported "
               "contributions. The summary tables do not show starting or ending cash balances, so this document "
               "cannot say where the difference came from (money carried over from an earlier campaign would "
               "explain it, but that is not shown here).\n")
    out.append(table(["Member", "Election", "Contributions ($)", "Expenses ($)"], gaps))
    bedc = conn.execute("SELECT COUNT(DISTINCT source_file || measure_id), MIN(meeting_date), MAX(meeting_date) FROM chunks "
                        "WHERE document_type = 'resolution' AND text LIKE '%Disclosure of Campaign Contributions%'").fetchone()
    out.append(f"\nIn the Township's own records, **{bedc[0]}** resolutions ({bedc[1]} to {bedc[2]}) state that "
               "the contractor filed a *Business Entity Disclosure of Campaign Contributions* with the Clerk "
               "(N.J.S.A. 19:44A-20.26). Those disclosure forms are kept by the Clerk and are not posted online "
               "(an OPRA request to the Clerk would get them); 6.8 compares ELEC's itemized contributions, which the "
               "user exported, with the payments in 6.6.\n")
    return "\n".join(out)


_ORD_3403 = ("2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf", 4,
             "The monetary thresholds of this Ordinance are: (i) a maximum of $300 per calendar year each for any "
             "purpose to any candidate or candidate committee for mayor or governing body")
_ORD_3539 = ("2023-12-19_ordinance_BOC_Ord_3539_Intro_5d81f3.pdf", 1,
             "the Act repeals local authority to impose more restrictive pay-to-play provisions than those in State "
             "Law, retroactive to January 1, 2023; and WHEREAS, the Act supersedes the Townships Ordinance No. 3403")
# Ordinance 3403 took effect 20 days after its adoption on 2018-12-04 (its Section 12); the Elections Transparency
# Act superseded it from 2023-01-01 (Ordinance 3539's recital).
_ORD_3403_IN_FORCE = ("2018-12-24", "2022-12-31")


_MONTHS = ("january february march april may june july august september october november december").split()
_TERM = re.compile(r"(" + "|".join(_MONTHS) + r")\s+(\d{1,2}),?\s+(\d{4})\s*(?:through|to|-)\s*(" + "|".join(_MONTHS)
                   + r")\s+(\d{1,2}),?\s+(\d{4})", re.I)


def _stated_term(desc: str) -> tuple[str, str] | None:
    """'Effective December 1, 2023 through December 31, 2024' -> ('2023-12-01', '2024-12-31')."""
    mm = _TERM.search(desc or "")
    if not mm:
        return None
    try:
        a = dt.date(int(mm.group(3)), _MONTHS.index(mm.group(1).lower()) + 1, int(mm.group(2)))
        b = dt.date(int(mm.group(6)), _MONTHS.index(mm.group(4).lower()) + 1, int(mm.group(5)))
    except ValueError:
        return None
    return (a.isoformat(), b.isoformat()) if a <= b else None


def _resolution_terms(desc: str) -> str:
    d = (desc or "").upper()
    if re.search(r"NON[- ]?FAIR\s+AND\s+OPEN", d):
        return "non-fair and open"
    if "FAIR AND OPEN" in d:
        return "fair and open"
    if re.search(r"\bBID\b|\bBIDS\b|BIDDER", d):
        return "bid"
    return "not stated"


def contributions_section(conn: sqlite3.Connection) -> str:
    """6.8: ELEC's itemized contributions (user-supplied) set beside the bill-list payments, organisations only."""
    out = ["\n### 6.8 Campaign contributions and Township payees (outside record supplied by the user)\n"]
    if not conn.execute("SELECT name FROM sqlite_master WHERE name = 'campaign_contributions'").fetchone() or \
            not conn.execute("SELECT 1 FROM campaign_contributions LIMIT 1").fetchone():
        return "\n".join(out + ["No itemized contributions have been imported (`python boc_campaign.py --contributions`).\n"])
    (src, n, first, last, total), = conn.execute(
        "SELECT source_file, COUNT(*), MIN(contribution_date), MAX(contribution_date), SUM(amount) "
        "FROM campaign_contributions GROUP BY source_file ORDER BY COUNT(*) DESC LIMIT 1").fetchall()
    chk = conn.execute(
        "SELECT COUNT(*), SUM(ABS(c.total - f.total_contributions) < 0.005) FROM (SELECT elec_eid, SUM(amount) AS total "
        "FROM campaign_contributions GROUP BY elec_eid) c JOIN campaign_finance f ON f.elec_eid = c.elec_eid").fetchone()
    out.append(f"`{src}` is ELEC's itemized contribution list for the five current commissioners, exported by the "
               f"user: **{n:,}** contributions, {first} to {last}, ${total:,.2f} in all. It is **not a Township "
               "record** and could not be checked against ELEC's website, which refuses automated access. As a "
               f"consistency check, the itemized amounts add up exactly to the summary totals in 6.7 for "
               f"**{chk[1]} of {chk[0]}** elections that appear in both. Cite a contribution by its spreadsheet row "
               "(each row is stored as one page of the file).\n")
    by_type = conn.execute(
        "SELECT member_key, SUM(amount), SUM(CASE WHEN is_individual = 1 THEN amount END), "
        "SUM(CASE WHEN contributor_type LIKE 'BUSINESS%' OR contributor_type LIKE 'CORP%' THEN amount END), "
        "SUM(CASE WHEN contributor_type LIKE '%PAC%' OR contributor_type LIKE '%UNION%' THEN amount END), "
        "SUM(CASE WHEN contributor_type LIKE 'MISC%' THEN amount END), COUNT(*) "
        "FROM campaign_contributions GROUP BY member_key ORDER BY SUM(amount) DESC").fetchall()
    m = lambda v: f"{v:,.2f}" if v else "0.00"
    out.append(table(["Recipient", "Contributions", "Total ($)", "From individuals ($)", "From businesses ($)",
                      "From PACs and unions ($)", "Unitemized small gifts ($)", "Other ($)"],
                     [(k, c, m(t), m(i), m(b), m(pac), m(misc), m(t - sum(x or 0 for x in (i, b, pac, misc))))
                      for k, t, i, b, pac, misc, c in by_type]))
    orgs = conn.execute(
        "SELECT contributor, contributor_type, COUNT(*), SUM(amount), GROUP_CONCAT(DISTINCT member_key), "
        "MIN(contribution_date), MAX(contribution_date), GROUP_CONCAT(row_number) FROM campaign_contributions "
        "WHERE is_individual = 0 AND contributor_type NOT LIKE 'MISC%' AND contributor_key NOT IN ('VARIOUS', '') "
        "GROUP BY contributor_key "
        "ORDER BY SUM(amount) DESC LIMIT 20").fetchall()
    out.append("\nThe 20 largest givers that are organisations (unions, PACs, party and candidate committees, "
               "businesses). Givers who are private individuals are not listed by name in this report.\n")
    out.append(table(["Giver", "ELEC type", "Gifts", "Total ($)", "To", "First", "Last", "Sheet rows"],
                     [(g, t, c, m(a), r, f, l, cell(rows, 60)) for g, t, c, a, r, f, l, rows in orgs]))
    twp = conn.execute(
        "SELECT member_key, COUNT(*), SUM(amount) FROM campaign_contributions WHERE employer_key IN "
        "('NUTLEYTWP', 'NUTLEYTOWNSHIP', 'TOWNSHIPNUTLEY') GROUP BY member_key ORDER BY COUNT(*) DESC").fetchall()
    if twp:
        out.append(f"\n**{sum(c for _, c, _ in twp)}** contributions (${sum(a for *_, a in twp):,.2f}) came from people "
                   "who gave the Township of Nutley as their employer: " +
                   ", ".join(f"{k} {c} (${a:,.2f})" for k, c, a in twp) + ". Township employees may lawfully give "
                   "to campaigns; this is listed because the commissioners direct the departments they work in.\n")

    if not conn.execute("SELECT 1 FROM campaign_vendor_matches LIMIT 1").fetchone():
        return "\n".join(out)
    out.append("\n**Givers whose name matches a payee on the Township's bill lists.** This is a match of *names*: "
               "'(similar name)' means one name begins with the other. An employee who lists a firm as employer is not "
               "the firm. Organisations only; matches on a private "
               "individual's own name are only counted.\n")
    rows = conn.execute(
        "SELECT match_basis, contributor_names, member_key, contributions, contributed, first_contribution, "
        "last_contribution, payee_names, payments, paid, first_payment, last_payment, resolutions, contribution_rows "
        "FROM campaign_vendor_matches WHERE individual = 0 ORDER BY paid DESC, member_key").fetchall()
    people = conn.execute("SELECT COUNT(DISTINCT name_key) FROM campaign_vendor_matches WHERE individual = 1").fetchone()[0]
    show = [(b.replace("contributor", "the giver").replace("employer", "giver's employer"), cell(nm, 50), k, c, m(a),
             f"{f} to {l}", cell(p, 50), pn, m(pd), f"{pf} to {pl}", cell(r or "", 90))
            for b, nm, k, c, a, f, l, p, pn, pd, pf, pl, r, _ in rows]
    out.append(table(["Payee is", "Name in ELEC", "To", "Gifts", "Given ($)", "Given", "Bill-list payee",
                      "Payments", "Paid ($)", "Paid", "Resolutions naming the payee"], show))
    out.append(f"\n({len(rows)} organisation matches; {people} more names match only a private individual's name and "
               "are not listed.) The full table is in `reports/campaign_vendor_matches.csv`.\n")
    write_csv("campaign_vendor_matches.csv",
              ["match_basis", "name_in_elec", "recipient", "contributions", "contributed", "first_contribution",
               "last_contribution", "payee_names", "payments", "paid", "first_payment", "last_payment",
               "resolutions_naming_payee", "contribution_sheet_rows"],
              [(b, nm, k, c, a, f, l, p, pn, pd, pf, pl, r, cr) for b, nm, k, c, a, f, l, p, pn, pd, pf, pl, r, cr in rows])

    # Timing: a gift in the year before a resolution that names the same payee.
    by_person = _seated_by_person(conn)
    persons = defaultdict(list)
    for key, person in conn.execute("SELECT DISTINCT member_key, person FROM member_terms"):
        persons[key].append(person)

    def seat(key: str, recipient: str) -> tuple[str | None, str | None]:
        """The member's time on the Board; with two members of one surname, the one whose first name ELEC shows."""
        names = persons.get(key, [])
        pick = [p for p in names if p.split()[0].upper() in (recipient or "").upper()] if len(names) > 1 else names
        return by_person.get(pick[0], (None, None)) if len(pick) == 1 else (None, None)

    timing, listed = [], set()      # a gift matched on both an exact and a similar name is listed once
    for b, nm, k, _, _, _, _, payee, *_x, res, crow in rows:
        awards = [(mm.group(1), mm.group(2)) for mm in re.finditer(r"(RES \d+-\d+) \((\d{4}-\d{2}-\d{2})\)", res or "")]
        if not awards:
            continue
        gifts = conn.execute(
            f"SELECT row_number, contribution_date, amount, recipient FROM campaign_contributions "
            f"WHERE row_number IN ({','.join('?' * len(crow.split(',')))}) AND member_key = ?",
            (*[int(x) for x in crow.split(",")], k)).fetchall()
        for mid, rdate in awards:
            desc = (conn.execute("SELECT description FROM agenda_items WHERE measure_id = ? AND meeting_date = ? LIMIT 1",
                                 (mid, rdate)).fetchone() or ("",))[0]
            says = _resolution_terms(desc)
            term = _stated_term(desc)
            for rn, gdate, amt, recipient in gifts:
                start, end = seat(k, recipient)
                if not gdate or (start and rdate < start) or (end and rdate > end):
                    continue  # undated, or the recipient was not on the Board when the resolution passed
                period = ("Ord. 3403 and state law" if _ORD_3403_IN_FORCE[0] <= rdate <= _ORD_3403_IN_FORCE[1]
                          else "state law")
                if gdate <= rdate and (dt.date.fromisoformat(rdate) - dt.date.fromisoformat(gdate)).days <= 365:
                    when = f"{(dt.date.fromisoformat(rdate) - dt.date.fromisoformat(gdate)).days} days before"
                elif says == "non-fair and open" and term and max(rdate, term[0]) <= gdate <= term[1]:
                    when = f"during the stated term ({term[0]} to {term[1]})"
                else:
                    continue
                if (rn, mid, rdate) in listed:
                    continue
                listed.add((rn, mid, rdate))
                timing.append((gdate, when, "the giver" if b.startswith("contributor") else "an employee of", cell(nm, 40),
                               m(amt), k, mid, rdate, cell(desc, 110), says, period, rn))
    timing.sort(key=lambda r: (r[7], r[0]))
    out.append(f"\n**Timing to check: {len(timing)} gifts made within 365 days before a resolution naming the same "
               "payee, or during the term a non-fair-and-open award states**, while the recipient sat on the Board. "
               "N.J.S.A. 19:44A-20.5 (current text, as amended by "
               "P.L.2023, c.30) says a municipality \"shall not enter into a contract having an anticipated value in "
               "excess of $17,500 ... with a business entity, except a contract that is awarded pursuant to a fair "
               "and open process, if, during the preceding one-year period, that business entity has made a "
               "contribution that is reportable by the recipient ... to any candidate committee of any person "
               "serving in an elective public office of that municipality when the contract is awarded\"; and such a "
               "business entity \"shall not make such a contribution ... during the term of that contract\". "
               "N.J.S.A. 19:44A-20.6 counts a gift by \"any person or other business entity having an interest "
               "therein\" as the firm's own (20.7: an interest is more than 10%), and 19:44A-20.8 requires the "
               "Township, before a non-fair-and-open award, to obtain \"a written certification that it has not made a "
               "contribution that would bar the award\" (that certification is in the Clerk's files, not online). "
               f"From late 2018 through 2022 the Township's own Ordinance 3403 also applied: \"{_ORD_3403[2]}\" "
               f"({cite(_ORD_3403[0], _ORD_3403[1])}); Ordinance 3539 records that state law superseded it: "
               f"\"{_ORD_3539[2]}\" ({cite(_ORD_3539[0], _ORD_3539[1])}).\n")
    refunds = conn.execute("SELECT COUNT(*) FROM campaign_contributions WHERE amount < 0").fetchone()[0]
    out.append("What this table cannot show: whether the giver is legally the same business entity as the payee; "
               "for employees, whether they held an interest of more than 10% (only then does 19:44A-20.6 count the "
               "gift as the firm's; Ordinance 3403 also counted partners and officers, "
               "2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf p.2); the contract's certified value; whether a gift "
               "ELEC lists was \"reportable\" in the statute's sense; and whether a contract not described as "
               f"\"non-fair and open\" was publicly bid. Returned gifts appear in ELEC's data as negative amounts; the "
               f"export has {refunds}. Contracts before 2023 fall under the earlier text of the statute, which is not "
               "stored here. Only ELEC can decide a violation (N.J.S.A. 19:44A-20.10 and 20.11 set the penalties). "
               "**None of this is a finding that a law was broken.**\n")
    out.append(table(["Gift date", "When", "Giver is", "Name in ELEC", "Amount ($)", "To", "Resolution", "Adopted",
                      "Resolution (agenda description)", "Agenda says", "Rules in force", "Sheet row"], timing))
    write_csv("campaign_timing.csv",
              ["gift_date", "when", "giver_is", "name_in_elec", "amount", "recipient", "resolution", "resolution_date",
               "agenda_description", "agenda_says", "rules_in_force", "sheet_row"], timing)
    return "\n".join(out)


_PO = re.compile(r"\b(\d{2})-?(\d{5})\b")          # "25-00890", also printed "2500890"
_PAYEE_FILLER = {"OF", "THE", "AND", "ACCT", "ACCOUNT", "CO", "COMPANY", "INC", "LLC", "CORP", "CORPORATION", "NJ",
                 "NEW", "JERSEY", "LTD", "LP", "PC", "PA"}


def payee_family(vendor: str) -> str:
    """'COUNTY OF ESSEX, NEW JERSEY', 'COUNTY OF ESSEX N.J' and 'COUNTY ESSEX NJ' -> 'COUNTYESSEX'."""
    plain = re.sub(r"['\u2019`]", "", vendor.upper())  # O'TOOLE and OTOOLE are one name
    toks = [t for t in re.findall(r"[A-Z0-9]+", plain) if len(t) > 1 and t not in _PAYEE_FILLER]
    return "".join(toks) or re.sub(r"[^A-Z0-9]", "", vendor.upper())


def payments_section(conn: sqlite3.Connection) -> str:
    """6.6: the bill lists, the largest payees, and the payments a member abstained on (joined by P.O. number)."""
    out = ["\n### 6.6 Bill-list payments\n"]
    if not conn.execute("SELECT name FROM sqlite_master WHERE name = 'bill_lists'").fetchone():
        return "\n".join(out + ["No bill lists have been ingested yet.\n"])
    n, first, last, lines = conn.execute(
        "SELECT COUNT(*), MIN(meeting_date), MAX(meeting_date), (SELECT COUNT(*) FROM payments) FROM bill_lists").fetchone()
    status = dict(conn.execute("SELECT status, COUNT(*) FROM bill_lists GROUP BY status").fetchall())
    out.append(f"**{n}** bill lists ({first} to {last}), **{lines:,}** payment lines. "
               f"{status.get('reconciled', 0)} lists add up exactly to their printed total; "
               f"{status.get('unreconciled', 0)} do not (mostly 2016 scans) and {status.get('no_stated_total', 0)} "
               "print no total, so sums that use them are marked. Every line, with its file and page, is in "
               "`reports/payments.csv`.\n")
    rows = conn.execute(
        "SELECT p.meeting_date, p.po_number, p.vendor, p.amount, b.status, p.source_file, p.page_number "
        "FROM payments p JOIN bill_lists b USING (source_file) ORDER BY p.meeting_date, p.page_number, p.line_no").fetchall()
    write_csv("payments.csv", ["meeting_date", "po_number", "vendor", "amount", "list_status", "source_file", "page"], rows)
    fam: dict[str, list] = {}
    for v, k, t, a, z in conn.execute("SELECT MIN(vendor), COUNT(*), SUM(amount), MIN(meeting_date), "
                                      "MAX(meeting_date) FROM payments GROUP BY vendor_key"):
        f = payee_family(v)
        g = fam.setdefault(f, [v, 0, 0.0, a, z, 0])
        if k > g[5]:
            g[0], g[5] = v, k                        # shown under its most frequent spelling
        g[1] += k; g[2] += t; g[3] = min(g[3], a); g[4] = max(g[4], z)
        g.append(v)
    top = sorted(fam.values(), key=lambda g: -g[2])[:20]
    out.append("Largest payees by total (school and county taxes, health benefits, pensions and bond payments are "
               "money the Township passes on, not purchases). One payee printed several ways ('CEDE & CO', "
               "'CEDE & COMPANY') is combined when the names differ only in punctuation and words such as OF, "
               "ACCT, CO, INC, NJ:\n")
    out.append(table(["Payee (most frequent spelling)", "Spellings", "Lines", "Total ($)", "First list", "Last list"],
                     [(g[0], len(g) - 6, g[1], f"{g[2]:,.2f}", g[3], g[4]) for g in top]))
    found = []
    for md, mid, who, raw, src, pg in conn.execute(
            "SELECT meeting_date, measure_id, commissioner, raw_text, source_file, page_number FROM vote_exceptions "
            "WHERE reason IN ('partial_abstention', 'partial_exception', 'partial_nay') ORDER BY meeting_date"):
        posted = conn.execute("SELECT 1 FROM bill_lists WHERE meeting_date = ?", (md,)).fetchone()
        for po in sorted({f"{a}-{b}" for a, b in _PO.findall(raw or "")}):
            hits = conn.execute("SELECT vendor, amount, source_file, page_number FROM payments WHERE meeting_date = ? "
                                "AND po_number = ?", (md, po)).fetchall()
            for vendor, amount, bsrc, bpg in hits or [(None, None, None, None)]:
                found.append((md, who, po, vendor or ("(not on that day's posted list)" if posted else "(bill list not online)"),
                              "" if amount is None else f"{amount:,.2f}",
                              cell(raw, 160), f"{src} p.{pg}", f"{bsrc} p.{bpg}" if bsrc else ""))
    write_csv("payment_abstentions.csv", ["meeting_date", "commissioner", "po_number", "vendor", "amount",
                                          "member_said", "minutes", "bill_list"], found)
    out.append(f"\nBill items a member voted on separately (\"Aye, with the exception of Item ...\"), matched to "
               f"the bill list by P.O. number: **{len(found)}**. Only Commissioner Tucci's vote on 18-01934 comes with a "
               "reason; for the others the table states who, what and where.\n" if any(r[2] == "18-01934" for r in found) else
               f"the bill list by P.O. number: **{len(found)}**. The table states only who, what and where.\n")
    out.append(table(["Date", "Member", "P.O.", "Payee", "Amount ($)", "What the member said", "Minutes", "Bill list"],
                     found))
    changed = [(md, po, f"{c.printed:,.2f}", f"{c.approved:,.2f}" if c.approved else "taken off", f"\"{cell(c.words, 210)}\"",
                cite(c.minutes_file, c.page_number), cite(c.bill_list, pg)) for c in corrections() for md, po, pg in conn.execute(
                    "SELECT meeting_date, po_number, page_number FROM payments WHERE source_file = ? AND po_number = ? AND "
                    "check_note <> ''", (c.bill_list, c.po_number))]
    if changed:
        out.append("\nLines the Board took off a list, or corrected, at a meeting. The totals in this report count what stood "
                   "afterwards, not what the list prints:\n")
        out.append(table(["List", "P.O.", "Printed ($)", "Afterwards ($)", "What was said", "Minutes", "Bill list"], changed))
    return "\n".join(out)


def _party(name: str) -> str:
    """The firm or person a notice names, without the street address that follows."""
    head = re.split(r",?\s+(?=\d)|,\s*P\.?\s?O\.?\s+Box|\s+P\.?\s?O\.?\s+Box", flat(name))[0]
    return head.strip(" ,;") or flat(name)


def since_notices(conn: sqlite3.Connection, since: str) -> str:
    """The ordinances and contracts the Clerk advertised for the meetings since a date, as the notices print them."""
    if not _has(conn, "contract_notices"):
        return ""
    out = ["\n### Ordinances adopted, by the Clerk's notices\n"]
    out.append(table(["Meeting", "Ordinance", "Roll call the notice prints", "Notice", "Note"], [
        (r[0], f"{r[1]}: {cell(r[2], 150)}", r[3], cite(r[4], r[5]), r[6]) for r in conn.execute(
            "SELECT meeting_date, ord_no, title, votes, source_file, COALESCE(vote_page, page_number), note FROM ordinance_notices "
            "WHERE step = 'adoption' AND meeting_date >= ? ORDER BY 1, 2", (since,))]))
    out.append("\n### Contracts, extensions and change orders, by the Clerk's notices\n")
    out.append(table(["Meeting", "Resolution", "Kind", "With", "Work", "Term", "Amount as printed", "Notice"], [
        (r[0], r[1], f"{r[2]}{f' No. {r[9]}' if r[9] else ''}{f' to {r[8]}' if r[8] else ''}", cell(_party(r[3]), 70),
         cell(mask_people(r[4]), 130), cell(r[5], 60), cell(r[6], 90), cite(r[7], r[10])) for r in conn.execute(
            "SELECT meeting_date, measure_id, kind, awarded_to, work, term, amount_words, source_file, original_measure, order_no, "
            "page_number FROM contract_notices WHERE meeting_date >= ? ORDER BY meeting_date, CAST(substr(measure_id, 5) AS INTEGER)",
            (since,))]))
    return "\n".join(out)


def notice_slips(conn: sqlite3.Connection) -> str:
    """Section 8.9: what the Clerk's published notices misprint, set beside the record they announce."""
    if not _has(conn, "contract_notices"):
        return ""
    rows = [(d or "", f"Ordinance {no}", {"adoption": "adopted", "introduction": "introduced"}[step], note, cite(src, pg)) for
            d, no, step, note, src, pg in conn.execute(
                "SELECT meeting_date, ord_no, step, note, source_file, page_number FROM ordinance_notices WHERE note LIKE '%The notice "
                "prints%' OR note LIKE '%is printed as%'")]
    rows += [(d or "", mid, kind, note, cite(src, pg)) for d, mid, kind, note, src, pg in conn.execute(
        "SELECT meeting_date, measure_id, kind, note, source_file, page_number FROM contract_notices WHERE note <> ''")]
    total = conn.execute("SELECT (SELECT COUNT(*) FROM ordinance_notices WHERE bound = 0) + (SELECT COUNT(*) FROM contract_notices)").fetchone()[0]
    if not rows:
        return ""
    return ("\n### 8.9 Slips in the Clerk's published notices\n\n"
            f"Of the **{total}** entries in the notices posted since 2021 (an ordinance or a contract each), **{len(rows)}** print a "
            "number, day or amount that the record they announce does not, or dates that cannot be right. A notice is what the "
            "public reads; the resolution or ordinance itself is what the Board acted on.\n\n"
            + table(["Meeting", "Measure", "Notice of", "What it prints", "Notice"], sorted(rows)) + "\n")


def since_section(conn: sqlite3.Connection, since: str, today: str) -> str:
    cp = copies(conn)
    out = [f"## 7. What changed after the {since} meeting\n"]
    out.append(table(["Date", "Meeting", "Cancelled", "Documents online", "Votes in the ledger"], [
        (m["date"], cell(m["title"], 70), "yes" if m["cancelled"] else "", ", ".join(m["docs"]) or "none",
         m["votes"]) for m in meeting_rows(conn, today) if m["date"] >= since]))
    out.append("\n### Documents posted for those meetings\n")
    out.append(table(["Meeting date", "Type", "File", "Pages"], [
        (r[0], r[1], f"`{r[2]}`" + (" (repeats another file)" if r[2] in cp else ""), r[3]) for r in conn.execute(
            "SELECT meeting_date, document_type, source_file, page_count FROM processed_files WHERE meeting_date >= ? "
            f"AND document_type NOT IN {OTHER_BODY_SQL} ORDER BY meeting_date, document_type, source_file", (since,))]))
    out.append("\n### Agenda items listed for those meetings\n")
    out.append(table(["Meeting date", "Item", "Type", "Agenda text", "Source"], [
        (r[0], r[1], r[2], cell(mask_people(r[3]), 170), cite(r[4], r[5])) for r in conn.execute(
            "SELECT meeting_date, measure_id, item_type, description, source_file, page_number FROM agenda_items "
            "WHERE meeting_date >= ? ORDER BY meeting_date, CAST(substr(measure_id, 5) AS INTEGER)", (since,))]))
    out.append(since_notices(conn, since))
    blank = conn.execute("SELECT meeting_date, source_file, COUNT(*) FROM vote_exceptions WHERE reason IN ('grid_blank', "
                         "'grid_incomplete') AND meeting_date >= ? GROUP BY 1, 2", (since,)).fetchall()
    out.append("\n### Vote records\n")
    n = conn.execute("SELECT COUNT(*) FROM votes WHERE meeting_date >= ?", (since,)).fetchone()[0]
    out.append(f"Votes in the ledger dated on or after {since}: **{n}**"
               + (", all from the Clerk's adoption notices" if n and not conn.execute(
                   "SELECT 1 FROM votes WHERE meeting_date >= ? AND vote_basis <> 'legal_notice' LIMIT 1", (since,)).fetchone()
                  else "") + ". Vote forms posted with no marks: "
               + ("; ".join(f"{d}: {c} forms in `{s}`" for d, s, c in blank) or "none") + ". Until minutes or marked "
               "forms are posted, no member's vote on the resolutions of these meetings can be stated.\n")
    return "\n".join(out)


def noticed_meetings(conn: sqlite3.Connection, calendar: set[str]) -> list[tuple[str, str, str, str]]:
    """Board meetings announced by a Sunshine notice on the Township's News page whose date is not on the meeting
    calendar: (meeting date, the notice's wording, file, published)."""
    if not _has(conn, "township_news"):
        return []
    from boc_news import notice_meeting
    out: dict[str, tuple[str, str, str, str]] = {}
    for pub, title, src, text in conn.execute(
            "SELECT n.published_on, n.title, n.source_file, p.text FROM township_news n JOIN pages p "
            "ON p.source_file = n.source_file AND p.page_number = 1 WHERE n.duplicate_of IS NULL ORDER BY 1"):
        got = notice_meeting(title, text, dt.date.fromisoformat(pub) if pub else None)
        if got and got[0].isoformat() not in calendar:
            # the notice's own clauses ('PLEASE TAKE NOTICE, ...'), which say who meets, why, and whether action is taken
            clauses = " ".join(re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()
                               if re.match(r"(?i)\s*PLEASE\s+TAKE\s+(?:FURTHER\s+)?N\s?O\s?T\s?I\s?C\s?E\b", ln))
            out.setdefault(got[0].isoformat(), (got[0].isoformat(), clauses or got[1], src, pub))
    return sorted(out.values())


_MONTH_RX = "January|February|March|April|May|June|July|August|September|October|November|December"
# 'March 21, 20223' (a misprinted year in the 2023 schedule) is kept so it can be shown as printed
_SCHED_DATE = re.compile(r"\b(" + _MONTH_RX + r")\s+(\d{1,2}),?\s+(20\d{2,3})\b")
_DAY_DATE = re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+(" + _MONTH_RX +
                       r")\s+(\d{1,2}),?\s+(20\d\d)\b")
_SCHED_HEAD = re.compile(r"(20\d\d)\s+BOARD\s+OF\s+COMMISSIONERS\s+(?:PUBLIC\s+)?MEETING\s+SCHEDULE")


def _doc_text(conn: sqlite3.Connection, src: str) -> str:
    return "\n".join(t for (t,) in conn.execute("SELECT text FROM pages WHERE source_file = ? ORDER BY page_number",
                                                 (src,)))


def board_schedules(conn: sqlite3.Connection) -> list[dict]:
    """The Board's annual meeting schedules among the Township's public notices: the year, the file, each date in
    its list of meetings (as printed), and any weekday printed beside a date that falls on another day."""
    out = []
    for src, in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'public_notice' AND "
                             "title LIKE '%Schedule%' AND (title LIKE '%Board of Commissioners%' OR title LIKE "
                             "'%BOC%') ORDER BY source_file"):
        text = _doc_text(conn, src)
        head = _SCHED_HEAD.search(text)
        if not head:
            continue
        year = head.group(1)
        # the list of dates follows the end-of-year paragraph ('... Formal action may be taken.'); the clerk's
        # publication dates below it fall in the year before
        ends = list(re.finditer(r"Formal\s+action\s+may\s+be\s+taken", text))
        block = text[ends[-1].start():] if ends else text
        dates: dict[str, str] = {}
        for m in _SCHED_DATE.finditer(block):
            y = m.group(3)
            if y != year and not (len(y) == 5 and y[:2] == year[:2] and y[-2:] == year[-2:]):
                continue
            try:
                d = dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {year}", "%B %d %Y").date().isoformat()
            except ValueError:
                continue
            dates.setdefault(d, m.group(0))
        wrong = []
        for m in _DAY_DATE.finditer(text):
            try:
                d = dt.datetime.strptime(f"{m.group(2)} {m.group(3)} {m.group(4)}", "%B %d %Y").date()
            except ValueError:
                continue
            if d.strftime("%A") != m.group(1):
                wrong.append((m.group(0), d.strftime("%A")))
        out.append({"year": year, "file": src, "dates": dates, "wrong_day": wrong})
    return out


_CONT_TO = re.compile(r"(?i)continued\s+(?:via\s+zoom\s+)?(?:on|to|until)\s+(?:[A-Z][a-z]+day,?\s+)?(" + _MONTH_RX +
                      r")\s+(\d{1,2}),?\s+(20\d\d)")
_SLASH_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b")


def meeting_notices(conn: sqlite3.Connection) -> dict[str, str]:
    """Board meetings announced by a notice on record, date -> the notice: a Sunshine notice on the News page
    (read by boc_news.notice_meeting), or a Board notice on the Public Notices pages, dated by the meeting it
    continues to ('will be continued via zoom on March 5, 2026'), else the date in its title, else the first
    weekday date in its text."""
    out: dict[str, str] = {}
    if _has(conn, "township_news"):
        from boc_news import notice_meeting
        for pub, title, src, text in conn.execute(
                "SELECT n.published_on, n.title, n.source_file, p.text FROM township_news n JOIN pages p ON "
                "p.source_file = n.source_file AND p.page_number = 1 WHERE n.duplicate_of IS NULL ORDER BY 1"):
            got = notice_meeting(title, text, dt.date.fromisoformat(pub) if pub else None)
            if got:
                out.setdefault(got[0].isoformat(), cite(src, 1))
    for src, title in conn.execute("SELECT source_file, title FROM processed_files WHERE document_type = "
                                   "'public_notice' ORDER BY source_file"):
        if notice_kind(title or "") != "Board of Commissioners meeting schedules and Sunshine notices" or \
                re.search(r"(?i)schedule|location change", title or ""):
            continue
        text = _doc_text(conn, src)
        day = None
        for rx, body in ((_CONT_TO, text), (_SCHED_DATE, title), (_SLASH_DATE, title), (_DAY_DATE, text)):
            m = rx.search(body or "")
            if not m:
                continue
            try:
                if rx is _SLASH_DATE:
                    day = dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
                elif rx is _DAY_DATE:
                    day = dt.datetime.strptime(f"{m.group(2)} {m.group(3)} {m.group(4)}", "%B %d %Y").date()
                else:
                    day = dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y").date()
            except ValueError:
                continue
            break
        if day:
            out.setdefault(day.isoformat(), cite(src, 1))
    return out


def schedule_check(conn: sqlite3.Connection, today: str) -> str:
    """Section 9: every date in the Board's published schedules against the meeting calendar, and every calendar
    meeting the schedules leave out, with the notice that announced it where one is on record."""
    scheds = board_schedules(conn)
    if not scheds:
        return ""
    cal = {m["date"]: m for m in meeting_rows(conn, today)}
    notices = meeting_notices(conn)
    law18 = _law_clause(conn, "N.J.S.A. 10:4-18", r"a schedule of the regular meetings of the public body to be held "
                        r"during the succeeding year\. Such schedule shall contain the location of each meeting to the "
                        r"extent it is known, and the time and date of each meeting\. In the event that such schedule "
                        r"is thereafter revised, the public body, within 7 days following such revision, shall post, "
                        r"mail and submit such revision in the manner described above\.")
    out = ["\n### 9.1 The Board's published meeting schedules against its meeting calendar\n",
           "Each year the Township publishes the Board's schedule of regular meetings as a public notice"
           + (f". The Open Public Meetings Act requires \"{law18}\" (N.J.S.A. 10:4-18)" if law18 else "")
           + f". Schedules for {', '.join(s['year'] for s in scheds)} are among the notices collected from the "
           "Township's website. Each date they list is set against the Township's meeting calendar, and each "
           "calendar meeting they leave out is listed with any notice of it on record. A notice not among the files "
           "collected may still have been published elsewhere, for example in a newspaper.\n"]
    summary, detail, csv_rows = [], [], []
    for sc in scheds:
        y, dates = sc["year"], sc["dates"]
        past = [d for d in sorted(dates) if d <= today]
        held = [d for d in past if d in cal and not cal[d]["cancelled"] and cal[d]["docs"]]
        bare = [d for d in past if d in cal and not cal[d]["cancelled"] and not cal[d]["docs"]]
        cancelled = [d for d in past if d in cal and cal[d]["cancelled"]]
        absent = [d for d in past if d not in cal]
        extra = [d for d in sorted(cal) if d.startswith(y) and d <= today and d not in dates and not cal[d]["cancelled"]]
        summary.append((y, cite(sc["file"], 1), len(dates), len(held), len(bare), len(cancelled), len(absent),
                        len(dates) - len(past), len(extra)))
        for d, printed in sorted(dates.items()):
            if not printed.endswith(y):
                detail.append((d, f"listed as \"{printed}\" (the year as printed)", "read as " + d, ""))
        for printed, real in sc["wrong_day"]:
            detail.append(("", f"the notice says \"{printed}\"", f"that date is a {real}", cite(sc["file"], 1)))
        for d in absent:
            near = [c for c in sorted(cal) if abs((dt.date.fromisoformat(c) - dt.date.fromisoformat(d)).days) <= 3
                    and c not in dates and not cal[c]["cancelled"]]
            shown = "; ".join(f"the calendar has a meeting on {c} ({cell(cal[c]['title'], 60)})" for c in near)
            detail.append((d, "listed", "no meeting on the calendar that day" + (f"; {shown}" if shown else ""),
                           "; ".join(f"{c}: {notices.get(c) or 'none among the files collected'}" for c in near)))
        for d in bare:
            detail.append((d, "listed", "on the calendar, with nothing posted for it", ""))
        tuesdays = [dt.date(int(y), mo, 1) + dt.timedelta(days=(1 - dt.date(int(y), mo, 1).weekday()) % 7 + w * 7)
                    for mo in range(1, 13) for w in (0, 2)]
        unread = [t.isoformat() for t in tuesdays if not any(
            abs((dt.date.fromisoformat(x) - t).days) <= 3 for x in dates)]
        if unread:
            detail.append(("", f"no date can be read near these first or third Tuesdays: {', '.join(unread)}",
                           "the notice's text layer prints some lines over each other" if y >= today[:4] else "",
                           cite(sc["file"], 1)))
        for d in extra:
            if any(abs((dt.date.fromisoformat(d) - dt.date.fromisoformat(a)).days) <= 3 for a in absent):
                continue                                                # shown above, beside the date it replaced
            m = cal[d]
            detail.append((d, "not listed", f"{cell(m['title'], 70)}; posted: {', '.join(m['docs']) or 'nothing'}",
                           notices.get(d) or "none among the files collected"))
        for d in sorted(set(dates) | set(extra)):
            m = cal.get(d)
            csv_rows.append((y, d, dates.get(d, ""), "yes" if d in dates else "no",
                             "" if not m else ("cancelled" if m["cancelled"] else "held" if m["docs"] else "on calendar"),
                             m["title"] if m else "", ", ".join(m["docs"]) if m else "", sc["file"]))
    out.append(table(["Year", "Schedule", "Dates read from it", "Held, with records online", "On the calendar, nothing "
                      "online", "Cancelled on the calendar", "Not on the calendar", "Still to come",
                      "Calendar meetings the schedule does not list"], summary))
    if detail:
        out.append("\nEach difference:\n")
        out.append(table(["Date", "In the schedule", "The calendar", "Notice of the meeting held instead, or of the "
                          "meeting not listed"], sorted(detail, key=lambda r: r[0] or "0")))
    write_csv("board_meeting_schedules.csv", ["year", "date", "printed", "in_schedule", "calendar", "calendar_title",
                                              "posted", "schedule_file"], csv_rows)
    return "\n".join(out) + "\n"


_NOTICE_KINDS = (
    ("Planning or Zoning Board decisions (notices of action)", r"notice of action"),
    ("Board of Commissioners meeting schedules and Sunshine notices",
     r"^(?=.*(?:board of commissioners|\bBOC\b)).*(?:schedule|location change|sunshine|special|workshop|"
     r"continuation|joint meeting|executive session)"),
    ("Other boards' meeting schedules and notices", r"schedule|annual notice|location change|meeting change|zoom "
     r"meeting|joint meeting"),
    ("Ordinances (introduction and adoption)", r"\bord(?:inance)?s?\b"),
    ("Change orders", r"change order"),
    ("Contract awards, extensions and agreements", r"award|contract|non-fair|non fair|\bf\s+o\b|cooperative|co-?op|"
     r"services agreement|extension|extended|counsel|reso\b|reso\.|resos\b|\brso\b"),
    ("Bids, RFQs and auctions", r"\bbids?\b|rfq|rfp|request for|sealed|legal ad|auction|bicycles"),
    ("Elections", r"election|primary|polling"),
    ("Budget and audit", r"budget|audit"),
    ("Redevelopment plans", r"redevelop|roche"),
)
_RES_ANCHOR = re.compile(r"(?i)\b(?:res(?:o(?:lution)?)?s?|rso)\.?(?:\s*-\s*|\s+)(?:no\.?\s*)?([\d,\s\-]{2,60}?\d{2})\b")


def notice_kind(title: str) -> str:
    t = title.split(":", 1)[-1]
    for kind, rx in _NOTICE_KINDS:
        if re.search(rx, t, re.I):
            return kind
    return "Other"


def notice_resolutions(text: str) -> set[str]:
    """Resolution numbers a notice names: 'Reso 336, 337, 343, 344, 349-25' gives five, each with the year '25'."""
    out = set()
    for m in _RES_ANCHOR.finditer(text):
        nums, year = [], None
        for tok in re.findall(r"\d{1,3}(?:-\d{2})?", m.group(1)):
            n, _, yy = tok.partition("-")
            nums.append(n)
            if yy:
                year = yy
                out.update(f"RES {int(x)}-{yy}" for x in nums if int(x))
                nums = []
    return out


def notices_summary(conn: sqlite3.Connection) -> str:
    """Section 9: what the Township's public notices hold, and the resolutions and ordinances they name that the
    online record does or does not have."""
    rows = conn.execute("SELECT f.source_file, f.title FROM processed_files f WHERE f.document_type = "
                        "'public_notice'").fetchall()
    if not rows:
        return ""
    kinds = Counter(notice_kind(t or "") for _, t in rows)
    st = dict(conn.execute("SELECT status, COUNT(*) FROM remote_documents WHERE source = 'site_notices' GROUP BY 1"))
    named_res: dict[str, str] = {}
    named_ord: dict[str, str] = {}
    for src, title in rows:
        text = (title or "") + "\n" + _doc_text(conn, src)
        if notice_kind(title or "") in ("Contract awards, extensions and agreements", "Change orders",
                                        "Bids, RFQs and auctions"):
            for r in notice_resolutions(text):
                named_res.setdefault(r, src)
        for m in re.finditer(r"(?i)\bord(?:inance)?\.?\s*(?:no\.?|number|#)?\s*(3[2-6]\d\d)\b", text):
            named_ord.setdefault(m.group(1), src)
    known_res = {r[0] for r in conn.execute("SELECT DISTINCT measure_id FROM votes WHERE measure_id LIKE 'RES %' "
                                            "UNION SELECT DISTINCT measure_id FROM agenda_items WHERE measure_id "
                                            "LIKE 'RES %'")}
    known_ord = {r[0] for r in conn.execute("SELECT ord_no FROM ordinance_headers")}
    missing_res = sorted((r for r in named_res if r not in known_res),
                         key=lambda r: (r.split("-")[1], int(r.split()[1].split("-")[0])))
    missing_ord = sorted(o for o in named_ord if o not in known_ord)
    out = ["\n### 9.2 The Township's public notices\n",
           f"The Township's website posts its legal notices on its Public Notices pages, one per year from 2016, and "
           f"its redevelopment plans on its Roche page. **{len(rows)}** of these files are on record "
           f"({st.get('duplicate', 0)} more were copies of a file already on record and {st.get('failed', 0)} "
           "could not be downloaded). The site gives them no dates; where a date is needed it comes from the "
           "notice's own text.\n",
           table(["Kind", "Files"], kinds.most_common()),
           f"\nThe ordinance notices name **{len(named_ord)}** ordinance numbers"
           + (f"; {len(named_ord) - len(missing_ord)} are in the ordinance ledger, and these are not: "
              + ", ".join(f"{o} ({cite(named_ord[o], 1)})" for o in missing_ord) if missing_ord
              else "; every one is in the ordinance ledger") + ".",
           f"\nThe notices of contract awards, change orders and bids name **{len(named_res)}** resolutions; "
           f"{len(named_res) - len(missing_res)} have a vote or an agenda line on record"
           + (". These are not in the online record, so the Clerk's files are the place to find them: "
              + "; ".join(f"{r} ({cite(named_res[r], 1)})" for r in missing_res) if missing_res else ".")
           + "\n"]
    out.append(notice_tables(conn))
    return "\n".join(out)


def notice_tables(conn: sqlite3.Connection) -> str:
    """The notices read entry by entry: two spreadsheets, and a count of the contracts by year and kind."""
    if not _has(conn, "contract_notices"):
        return ""
    ords = conn.execute("SELECT meeting_date, ord_no, step, hearing_date, title, votes, posted_in, posted_on, bound, note, source_file, "
                        "page_number FROM ordinance_notices ORDER BY meeting_date, ord_no, step, source_file").fetchall()
    write_csv("ordinance_notices.csv", ["meeting_date", "ordinance", "step", "hearing_date", "title", "roll_call_printed", "posted_in",
                                        "posted_on", "bound_in_minutes", "note", "source_file", "page"], [tuple(r) for r in ords])
    cons = conn.execute("SELECT meeting_date, measure_id, kind, process, awarded_to, work, term, amount_words, amount, original_measure, "
                        "order_no, posted_in, posted_on, note, source_file, page_number FROM contract_notices ORDER BY meeting_date, "
                        "CAST(substr(measure_id, 5) AS INTEGER), source_file").fetchall()
    write_csv("contract_notices.csv", ["meeting_date", "measure", "kind", "process", "with", "work", "term", "amount_as_printed", "amount",
                                       "original_contract", "change_order_no", "posted_in", "posted_on", "note", "source_file", "page"],
              [(*r[:4], _party(r[4]), mask_people(r[5]), *r[6:]) for r in cons])
    years = sorted({r[0][:4] for r in cons if r[0]})
    kinds = [k for k, _ in Counter(r[2] for r in cons).most_common()]
    count = Counter((r[2], (r[0] or "")[:4]) for r in cons)
    return (f"\nRead entry by entry, the notices give **{len(ords)}** introductions and adoptions of ordinances "
            f"({sum(r[8] for r in ords)} of them copies bound in the 2011–2014 minutes; `reports/ordinance_notices.csv`) and **{len(cons)}** "
            "contracts, extensions, agreements and change orders (`reports/contract_notices.csv`), by the year of the meeting:\n\n"
            + table(["Kind", *years], [(k, *(count[k, y] or "" for y in years)) for k in kinds])
            + "\n\nThe count follows what is posted, not what was awarded"
            + (f": of {', '.join(few)} fewer than 20 are on the page." if (few := [y for y in years if sum(count[k, y] for k in kinds) < 20])
               else ".") + "\n")


def missing_records(conn: sqlite3.Connection, today: str) -> str:
    out = ["## 9. Records not online (what an OPRA request would need to ask for)\n"]
    meetings = [m for m in meeting_rows(conn, today) if not m["cancelled"] and m["date"] <= today]
    first = conn.execute("SELECT MIN(meeting_date) FROM processed_files WHERE document_type != 'law'").fetchone()[0]
    listed = listed_minutes(conn)
    by_date: dict[str, list[dict]] = defaultdict(list)
    for r in listed:
        by_date[r["minutes_of"]].append(r)
    inside = {m["date"]: held for m in meetings if not m["minutes"]
              and (held := continued_inside(conn, dt.date.fromisoformat(m["date"])))}
    nomin = [m for m in meetings if not m["minutes"] and m["date"] not in inside]

    def approval(day: str) -> str:
        return "; ".join(f"{r['agenda_date']} agenda ({cite(r['agenda_file'], r['page'])})" for r in by_date.get(day, [])
                         if r["status"] == "not online") or ""

    out.append(f"- The online record starts **{first}**. Nothing earlier is posted on either Township site.\n"
               f"- Held meetings with **no minutes online: {len(nomin)}**. For those dates, whatever else is online "
               "is listed; `votes` counts any votes read from signed vote forms posted with the resolutions or printed in "
               "the Clerk's adoption notices. The last "
               "column gives the later agenda that lists the meeting's minutes for the Board's approval (its MINUTES "
               "heading), where one does: those minutes were written, but are not posted.\n")
    out.append(table(["Date", "Meeting", "Online for that date", "Votes from forms and notices", "Minutes listed for approval on"],
                     [(m["date"], cell(m["title"], 60), ", ".join(m["docs"]) or "nothing", m["votes"],
                       approval(m["date"])) for m in nomin]))
    for r in repeated_transcripts(conn):
        out.append(f"\n- **The {r['day']} transcript is online only in part.** From p.{r['first']} on, the posted file is "
                   f"the {r['other'][:10]} transcript again (section 8.1), so what was said and voted that night after "
                   f"p.{r['first'] - 1} is not online.")
    if inside:
        out.append(f"\n- {len(inside)} more calendar dates are continued sittings recorded inside an earlier "
                   "meeting's minutes: " + "; ".join(f"{d} ({h})" for d, h in sorted(inside.items())) + ".")
    calendar = {m["date"] for m in meeting_rows(conn, today)}
    offcal = [r for r in listed if r["status"] == "not online" and r["minutes_of"] not in calendar]
    if offcal:
        out.append(f"\n- Meetings **missing from the Township's meeting calendar** whose minutes a later agenda lists for "
                   f"approval, with no minutes online: **{len(offcal)}**. The agenda's line is quoted as printed.\n")
        out.append(table(["Meeting", "The agenda's line", "Listed on"],
                         [(r["minutes_of"], cell(r["line"], 110), f"{r['agenda_date']} agenda, "
                           f"{cite(r['agenda_file'], r['page'])}") for r in offcal]))
    noticed = noticed_meetings(conn, calendar)
    if noticed:
        quorum = sum(1 for _, w, _, _ in noticed if re.search(r"(?i)may\s+be\s+present", w))
        out.append(f"\n- Board meetings **announced by Sunshine notice** on the Township's News page but missing "
                   f"from its meeting calendar: **{len(noticed)}**. {quorum} of the notices say a quorum of the Board "
                   "\"may be present\" at another body's meeting or an event; the rest announce a meeting the Board "
                   "holds. Each notice is quoted as posted; the last column gives the later agenda that lists the "
                   "meeting's minutes for approval, where one does.\n")
        out.append(table(["Meeting", "The notice", "Notice file (published)", "Minutes listed for approval on"],
                         [(d, cell(w, 420), f"`{src}` ({pub})", approval(d) or "none found")
                          for d, w, src, pub in noticed]))
    execs = [r for r in listed if r["status"].startswith("executive")]
    odd = [r for r in listed if r["status"].startswith("date as printed")]
    if execs:
        out.append(f"\n- The MINUTES lists of agendas also name **{len(execs)}** sets of executive (closed) session "
                   f"minutes, of meetings from {min(r['minutes_of'] for r in execs)} to {max(r['minutes_of'] for r in execs)}"
                   "; later agendas list them under their own EXECUTIVE MINUTES heading. None is posted.")
    if odd:
        out.append("- Dates printed in an agenda's minutes list that fall after the agenda itself, so cannot be read as "
                   "given (not used): " + "; ".join(f"\"{r['line']}\" ({r['agenda_date']} agenda, "
                                                   f"{cite(r['agenda_file'], r['page'])})" for r in odd) + ".")
    write_csv("minutes_listed.csv", ["minutes_of", "agenda_note", "agenda_line", "agenda_date", "agenda_file", "page",
                                     "on_calendar", "status"],
              [(r["minutes_of"], r["note"], r["line"], r["agenda_date"], r["agenda_file"], r["page"],
                r["on_calendar"], r["status"]) for r in listed])
    bl_dates = {r[0] for r in conn.execute("SELECT DISTINCT meeting_date FROM bill_lists")} if _has(conn, "bill_lists") else set()
    if bl_dates:
        first_bl = min(bl_dates)
        nobill = [m["date"] for m in meetings if m["date"] >= first_bl and m["date"] not in bl_dates
                  and dt.date.fromisoformat(m["date"]).weekday() == 1
                  and not re.search(r"(?i)special|re-?org|work|budget|emergency", m["title"])]
        if nobill:
            out.append(f"\n- Regular (Tuesday) meetings since {first_bl} with **no bill list online: {len(nobill)}** "
                       f"({', '.join(nobill)}). The Board approves the bills at each regular meeting.")
    blank = conn.execute("SELECT substr(meeting_date, 1, 4), COUNT(*) FROM vote_exceptions WHERE reason IN "
                         "('grid_blank', 'grid_incomplete') GROUP BY 1").fetchall()
    out.append("\n- Vote forms posted **before the vote was filled in**, by year (a form posted in two files counts "
               "twice): " + ", ".join(f"{y}: {n}" for y, n in blank) + ".")
    left_out = conn.execute("SELECT meeting_date, measure_id, commissioner, MIN(source_file), page_number FROM "
                            "vote_exceptions WHERE reason = 'grid_column_blank' GROUP BY 1, 2, 3 ORDER BY 1").fetchall()
    if left_out:
        out.append("- Filled-in vote forms with **no mark for one member**: "
                   + "; ".join(f"{mid} of {d}, {k.title()} ({cite(s, p)})" for d, mid, k, s, p in left_out)
                   + ".")
    ahead = conn.execute("SELECT meeting_date, measure_id, source_file, page_number, raw_text FROM vote_exceptions WHERE "
                         "reason = 'grid_incomplete' ORDER BY meeting_date, page_number").fetchall()
    if ahead:
        out.append("  Of these, " + str(len(ahead)) + " were filled in for one member only and posted unsigned, so they show "
                   "how no one voted:\n")
        out.append(table(["Meeting", "Measure", "What the form holds", "Source"],
                         [(d, mid, cell(re.sub(r"; every other.*$", "", t).replace("Record of Vote table filled in for ", ""), 90),
                           cite(s, p)) for d, mid, s, p, t in ahead]))
    cp = copies(conn)
    unfiled = [r for r in conn.execute(
        "SELECT meeting_date, source_file, page_number, raw_text FROM vote_exceptions WHERE reason = 'grid_unassigned' "
        "ORDER BY meeting_date, source_file, page_number").fetchall() if r[1] not in cp]
    if unfiled:
        by_year = collections.Counter((r[0] or "undated")[:4] for r in unfiled)
        quoted = [(r[0], cite(r[1], r[2]), cell(m.group(1), 80)) for r in unfiled
                  if (m := re.search(r"number line reads: (.*)\)$", r[3]))]
        out.append(f"- Signed vote forms whose **resolution number cannot be read: {len(unfiled)}** (by year: "
                   + ", ".join(f"{y}: {n}" for y, n in sorted(by_year.items())) + "). Their marks are credited to no "
                   "resolution; the transcript's roll call, where there is one, still counts. Each is in "
                   "`vote_exceptions` (reason `grid_unassigned`) with its file and page. The forms below show the "
                   "number line as scanned: blank, \"NA\", or too damaged to read.\n")
        if quoted:
            out.append(table(["Date", "Form", "The number line as scanned"], quoted))
            out.append("")
    unread = conn.execute("SELECT COUNT(*) FROM vote_exceptions e WHERE reason IN ('grid_unreadable', "
                          "'grid_unassigned', 'not_recorded', 'unrecognized_response', 'no_response') AND NOT EXISTS "
                          "(SELECT 1 FROM votes v WHERE v.meeting_date = e.meeting_date AND v.measure_id = e.measure_id "
                          "AND v.commissioner = e.commissioner)").fetchone()[0]
    out.append(f"- Roll-call entries that could not be read from any posted copy: **{unread:,}** "
               "(listed in the `vote_exceptions` table with file and page).")
    out.append("- Executive (closed) session minutes are not posted; the Board approves them separately "
               "(for example 2026-02-03 minutes p.4).\n")
    out.append("Under N.J.S.A. 47:1A-1.1 the custodian of a municipality's records is the municipal clerk; "
               "under 47:1A-5 the custodian must answer \"as soon as possible, but not later than seven business days "
               "after receiving the request\"; under 10:4-14 minutes must be \"promptly available to the public\" "
               "(full text in section 10).\n")
    write_csv("meetings.csv", ["date", "title", "cancelled", "minutes", "agenda", "resolution", "ordinance",
                               "votes", "media", "documents"],
              [(m["date"], m["title"], m["cancelled"], m["minutes"], m["agenda"], m["resolution"], m["ordinance"],
                m["votes"], m["media"], "; ".join(m["docs"])) for m in meeting_rows(conn, today)])
    out.append(schedule_check(conn, today))
    out.append(notices_summary(conn))
    return "\n".join(out)


LAW: tuple[tuple[str, tuple[tuple[str, object], ...]], ...] = (
    ("Form of government: the Walsh Act (commission form)", (
        ("40:70-1", None), ("40:72-1", None), ("40:72-2", None), ("40:72-4", None), ("40:72-5", None),
        ("40:72-6", None), ("40:72-7", None), ("40:72-10", None), ("40:72-11", None), ("40:72-12", None),
        ("40:73-1", None), ("40:73-6", None), ("40:74-1", None), ("40:75-2", 700))),
    ("Ordinances, bonds and referendum", (
        ("40:49-2", 1500), ("40A:2-17", r"[^.]*2/3 of the full membership[^.]*\."), ("40A:2-18", None),
        ("40:74-5", 1200))),
    ("Open Public Meetings Act", (
        ("10:4-6", None), ("10:4-9", 900), ("10:4-12", 2600), ("10:4-13", None), ("10:4-14", None), ("10:4-15", 900))),
    ("Open Public Records Act", (
        ("47:1A-1", 900), ("47:1A-1.1", r"\"Custodian of a government record\".*?designated by formal action of "
                                         r"that agency's director or governing body, as the case may be\."),
        ("47:1A-5", r"\(1\) Unless a shorter time period.{0,700}?receiving the request[^.]*\."))),
    ("Contracts, pay-to-play and ethics", (
        ("40A:11-4", 900), ("40A:11-5", 1100), ("19:44A-20.5", 1300),
        ("19:44A-20.7", r"\"fair and open process\" means.*?publicly opened and announced when awarded\."),
        ("40A:9-22.5", 2300), ("40A:9-22.6", 900))),
    ("Salaries, budget caps, redevelopment and tax exemptions", (
        ("40A:9-165", 1000), ("40A:4-45.14", 700), ("40A:12A-6", 700), ("40A:20-12", 700))),
)


def _excerpt(text: str, spec: object) -> str:
    body = text.split("\n", 1)[1] if "\n" in text else text
    body = flat(body)
    if spec is None:
        return body
    if isinstance(spec, int):
        if len(body) <= spec:
            return body
        cut = body[:spec]
        return cut[: cut.rfind(". ") + 1 or spec] + " …"
    m = re.search(str(spec), body, re.S)
    return ("… " + flat(m.group(0)) + " …") if m else body[:600] + " …"


def law(conn: sqlite3.Connection) -> str:
    out = ["## 10. New Jersey law that governs the Board (verbatim)\n",
           "Text is quoted from the statute corpus stored in the database; each heading gives the section and the "
           "corpus version. A quote marked … is an excerpt.\n"]
    for heading, sections in LAW:
        out.append(f"### {heading}\n")
        for sec, spec in sections:
            r = conn.execute("SELECT heading, text, version FROM law_sections WHERE section = ? LIMIT 1", (sec,)).fetchone()
            if not r:
                out.append(f"- N.J.S.A. {sec}: not in the stored corpus.\n")
                continue
            out.append(f"**N.J.S.A. {sec}. {cell(r[0])}** ({cell(r[2])})\n\n> {_excerpt(r[1], spec)}\n")
    out.append("### Statutes the Board's own documents cite most\n")
    out.append(table(["Citation", "Times cited", "First", "Last"], conn.execute(
        "SELECT normalized, COUNT(*), MIN(meeting_date), MAX(meeting_date) FROM law_citations WHERE source_file NOT "
        f"IN (SELECT source_file FROM processed_files WHERE document_type IN {NOT_BOARD_SQL}) GROUP BY 1 "
        "ORDER BY 2 DESC LIMIT 30")))
    return "\n".join(out)


_XREF = re.compile(r"(?i)ORDINANCE\s+(?:NO\.?|#|NUMBER)\s*(\d{4}),?\s+(?:WHICH\s+WAS\s+)?(?:FINALLY\s+)?(?:PASSED|ADOPTED)"
                   r"\s+(?:ON\s+)?(?:SECOND\s+READING\s+ON\s+)?((?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|"
                   r"SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s+\d{1,2},?\s+\d{4})")


def repeated_transcripts(conn: sqlite3.Connection) -> list[dict]:
    """Transcripts with pages that are an earlier meeting's again: the pages, the words the file's own part breaks off
    with, a certification dated before the meeting, and the Board's approval printed after them."""
    out = []
    if not _has(conn, "repeated_pages"):
        return out
    for src, day, other, first, last, q1, q2, share in conn.execute(
            "SELECT r.source_file, f.meeting_date, r.same_as, MIN(r.page_number), MAX(r.page_number), MIN(r.same_page), "
            "MAX(r.same_page), AVG(r.similarity) FROM repeated_pages r JOIN processed_files f USING (source_file) "
            "GROUP BY r.source_file, r.same_as ORDER BY f.meeting_date").fetchall():
        text = {n: flat(t) for n, t in conn.execute("SELECT page_number, text FROM pages WHERE source_file = ?", (src,))}
        certified = next(((m.group(1), n) for n in range(first, last + 1)
                          if (m := re.search(r"\bDate:\s*([A-Z][a-z]+ \d{1,2}, \d{4})", text.get(n, "")))
                          and dt.datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat() < day), None)
        approved = re.search(r"\bmeeting transcription approved by the Board of Commissioners\b.{0,60}?\bmeeting held on"
                             r".{0,14}?([A-Z][a-z]+ \d{1,2}, \d{4})", text.get(last + 1, ""))
        out.append(dict(src=src, day=day, other=other, first=first, last=last, q1=q1, q2=q2, share=share,
                        breaks=text.get(first - 1, "")[-215:].split(" ", 1)[-1], certified=certified,
                        approved=(approved.group(1), last + 1) if approved else None))
    return out


def discrepancies(conn: sqlite3.Connection) -> str:
    out = ["## 8. Inconsistencies found in the Township's own documents\n"]
    cp = conn.execute("SELECT source_file, same_as, rule FROM document_copies ORDER BY source_file").fetchall() \
        if copies(conn) else []
    out.append(f"### 8.1 Files posted more than once under different names: {len(cp)}\n")
    out.append("Each is counted once (the `document_copies` table). Rules: `identical_text` = the same words; "
               "`same_packet_ocr` = the portal and archive scans of one packet.\n")
    out.append(table(["Posted file", "Repeats", "Rule"], [(f"`{a}`", f"`{b}`", r) for a, b, r in cp]))
    for r in repeated_transcripts(conn):
        out.append(f"\n**A transcript that goes on with another meeting's.** `{r['src']}` p.{r['first']}–{r['last']} are "
                   f"p.{r['q1']}–{r['q2']} of `{r['other']}` again ({r['share']:.0%} of the words on average; most of the "
                   "rest is the presiding member's name, changed, and scanning differences). The file's own part breaks "
                   f"off on p.{r['first'] - 1}: \"…{r['breaks']}\""
                   + (f" The certification on p.{r['certified'][1]} is dated {r['certified'][0]}, before the {r['day']} "
                      "meeting took place." if r["certified"] else "")
                   + (f" The Board approved this file as the meeting's transcript on {r['approved'][0]} "
                      f"(p.{r['approved'][1]})." if r["approved"] else "")
                   + f" No vote or statement on those pages is counted for {r['day']}.\n")
    out.append("\n### 8.2 File name and document disagree on the ordinance number\n")
    rows = []
    for no, src, page in conn.execute("SELECT ord_no, source_file, page_number FROM ordinance_headers "
                                      "WHERE file_kind != 'minutes'"):
        m = re.search(r"(?i)ord(?:inance)?[_ -]*(?:intro[_ -]*)?(\d{4})", src.split("_", 2)[-1])
        if m and m.group(1) != no and not conn.execute(
                "SELECT 1 FROM ordinance_headers WHERE source_file = ? AND ord_no = ?", (src, m.group(1))).fetchone():
            rows.append((f"`{src}`", m.group(1), no, f"p.{page}"))
    out.append(table(["File", "Number in file name", "Number printed in the document", "Page"], rows))
    out.append("\n### 8.3 A later document gives a different adoption date than the ordinance's own copy\n")
    own = {r["ord_no"]: r for r in ordinance_rows(conn)}
    rows = []
    seen: set = set()
    for src, page, text in conn.execute("SELECT source_file, page_number, text FROM pages WHERE text LIKE '%rdinance%' "
                                        "AND (text LIKE '%dopted%' OR text LIKE '%ADOPTED%' OR text LIKE '%assed%')"):
        for m in _XREF.finditer(flat(text)):
            no = m.group(1)
            try:
                said = dt.datetime.strptime(re.sub(r",", "", m.group(2)).title(), "%B %d %Y").date().isoformat()
            except ValueError:
                continue
            r = own.get(no)
            if not r:
                continue
            known = set(filter(None, (r["adopted_explicit"] + "; " + r["adopt_copy_date"]).split("; ")))
            known |= {v.split(" ")[0] for v in r["adoption_vote"].split("; ") if v}
            if known and said not in known and (no, said) not in seen:
                seen.add((no, said))
                rows.append((no, said, ", ".join(sorted(known)), f"\"{cell(m.group(0), 120)}\"", cite(src, page)))
    out.append(table(["Ord.", "Date stated", "Date(s) in the ordinance's own record", "Words", "Source"], rows))
    out.append("\n### 8.4 Hearing held on a different date than the introduction copy scheduled\n")
    rows = []
    for r in own.values():
        sched = set(filter(None, r["hearing_scheduled"].split("; ")))
        done = set(filter(None, (r["adopted_explicit"] + "; " + r["adopt_copy_date"]).split("; ")))
        done |= {v.split(" ")[0] for v in r["adoption_vote"].split("; ") if v}
        if sched and done and not (sched & done):
            rows.append((r["ord_no"], cell(r["title"], 90), ", ".join(sorted(sched)), ", ".join(sorted(done))))
    out.append(table(["Ord.", "Title", "Hearing scheduled at introduction", "Adoption date in the record"], rows))
    out.append("\n### 8.5 Two sources disagree on a member's vote\n")
    out.append("Where a transcript and the signed vote form disagree, the ledger keeps the signed form and the "
               "transcript's reading is listed here; where two copies of a signed form disagree, neither is entered. "
               "'transcript=ABSENT' means the transcript shows the member out of the room for that vote (for "
               "example, another member answering the call with 'He stepped out'). The Clerk's published notice of an "
               "ordinance's adoption also prints the roll call: where it differs from the transcript, the transcript's vote "
               "stands and the notice's is listed.\n")
    out.append(table(["Date", "Measure", "Member", "What each source shows", "Source"], [
        (r[0], r[1], r[2], cell(r[3], 220), cite(r[4], r[5])) for r in conn.execute(
            "SELECT meeting_date, measure_id, commissioner, raw_text, source_file, page_number FROM vote_exceptions "
            "WHERE reason = 'source_conflict' ORDER BY meeting_date")]))
    out.append("\nA member asking, on the record, to be marked as voting yes (word for word from the transcript):\n")
    out.append(table(["Date", "Words", "The ledger for that member that day", "Source"], recorded_vote_requests(conn)))
    out.append(audit_vs_minutes(conn))
    out.append(docket_parties(conn))
    out.append(website_service_claims(conn))
    out.append(notice_slips(conn))
    return "\n".join(out)


_SERVICE_CLAIM = re.compile(r"(?P<name>[A-Z][a-z]+(?:\s+[A-Z]\.)?\s+[A-Z][a-z]+),[^.]{0,60}?\b(?:had|has|with)\s+"
                            r"(?P<q>over|almost|nearly|more than)?\s*(?P<n>\d{1,2})\s+years\s+of\s+service")


def website_service_claims(conn: sqlite3.Connection) -> str:
    """'his father, Peter C. Scarpelli, a former Mayor of Nutley, had over 39 years of service on the Nutley Board
    of Commissioners' (a biography) against the website's own roster and the minutes."""
    if not _has(conn, "township_roster"):
        return ""
    rows = []
    for src, text in conn.execute("SELECT p.source_file, p.text FROM pages p JOIN processed_files f USING "
                                  "(source_file) WHERE f.document_type = 'township_page'"):
        for m in _SERVICE_CLAIM.finditer(flat(text)):
            r = conn.execute("SELECT years, first_year, last_year FROM township_roster WHERE list = 'commissioners' "
                             "AND lower(name) = lower(?)", (m.group("name"),)).fetchone()
            if not r or not r[1] or not r[2] or abs((r[2] - r[1]) - int(m.group("n"))) <= 2:
                continue
            said = conn.execute("SELECT quote, source_file, page_number FROM member_history WHERE person = ? AND "
                                "quote LIKE '%years%' ORDER BY said_on LIMIT 1", (m.group("name"),)).fetchone()
            rows.append((m.group("name"), f"\"{cell(m.group(0), 160)}\" ({cite(src, 1)})",
                         f"\"{r[0]}\" ({cite(_ROSTER_SRC, 1)})",
                         f"\"{cell(said[0], 120)}\" ({cite(said[1], said[2])})" if said else ""))
    if not rows:
        return ""
    return ("\n### 8.8 The Township's website and its own records give different years of service\n\n"
            + table(["Person", "A biography on the website says", "The website's roster prints",
                     "The minutes say"], rows)
            + "\n\nThe roster prints one period per person, so it would not show any earlier service by the same "
            "person.\n")


# 'Madam Clerk, can you mark me down as yes on Resolution 214-20?' (2020-10-06 p.76); 'can you mark me yes on the
# resolutions I missed, please?' (2025-07-01 p.129)
_MARK_ME = re.compile(r"(?i)\b(?:mark|put|record|count|list)\s+me\s+(?:down\s+)?(?:as\s+)?(?:a\s+)?(?:yes|aye|in\s+favor)\b")


def recorded_vote_requests(conn: sqlite3.Connection) -> list[tuple]:
    """Transcript passages where a member asks the clerk to record a yes vote: the member's words and the clerk's
    answer, with the file and page."""
    rows = []
    for src, page, text in conn.execute(
            "SELECT p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f ON f.source_file = "
            "p.source_file WHERE f.document_type = 'minutes' AND (p.text LIKE '%mark me%' OR p.text LIKE '%put me%' "
            f"OR p.text LIKE '%record me%' OR p.text LIKE '%count me%' OR p.text LIKE '%list me%') AND {OWN_PAGE} "
            "ORDER BY p.source_file, p.page_number"):
        t = flat(text)
        for m in _MARK_ME.finditer(t):
            start = max((x.start() for x in re.finditer(r"(?:COMMISSIONER|MAYOR|DEPUTY MAYOR) [A-Z][A-Z'-]+:",
                                                        t[: m.start()])), default=max(0, m.start() - 160))
            reply = re.search(r"(?:MADAM CLERK|THE CLERK):[^:]{0,60}?(?=[A-Z]{3,}[A-Z .'-]*:|$)", t[m.end():])
            end = m.end() + (reply.end() if reply else 80)
            words = t[start:end].strip()
            who = re.match(r"(?:COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z][A-Z'-]+):", words)
            rows.append((src[:10], f"\"{cell(words, 300)}\"", _request_context(conn, src[:10], who.group(1) if who
                                                                               else None, words), cite(src, page)))
    return rows


def _request_context(conn: sqlite3.Connection, day: str, member: str | None, words: str) -> str:
    """The ledger for the member on that day: the vote on each resolution named in the request, or else the
    member's flagged votes that day (a source conflict or a vote not recorded)."""
    if not member:
        return ""
    named = [f"RES {n}" for n in re.findall(r"\b(\d{1,3}-\d{2})\b", words)]
    out = []
    for mid in named:
        for vote, basis, src, pg in conn.execute(
                "SELECT vote, vote_basis, source_file, page_number FROM votes WHERE meeting_date = ? AND measure_id = ?"
                " AND commissioner = ?", (day, mid, member)):
            out.append(f"{mid}: {vote} ({basis.replace('_', ' ')}, {cite(src, pg)})")
    if not named:
        for mid, reason, raw in conn.execute(
                "SELECT measure_id, reason, raw_text FROM vote_exceptions WHERE meeting_date = ? AND commissioner = ? "
                "AND reason IN ('source_conflict', 'not_recorded') ORDER BY measure_id", (day, member)):
            out.append(f"{mid}: {cell(raw, 110)}")
    return "; ".join(out)


_OFFICE_WORDS = {"Mayor": r"\bMayor\b", "Director of Public Affairs": r"Public\s+Affairs",
                 "Director of Revenue and Finance": r"Revenue\s+(?:and|&)\s+Finance",
                 "Director of Public Safety": r"Public\s+Safety", "Director of Public Works": r"Public\s+Works",
                 "Director of Parks and Public Property": r"Parks\s+(?:and|&)\s+Public\s+Property"}


def audit_vs_minutes(conn: sqlite3.Connection) -> str:
    """Who held each office during each audited year: the Board's own records (member_offices, from the
    reorganization minutes and resolutions) against the audit's Officials in Office schedule."""
    if not _has(conn, "audit_officials"):
        return ""
    years = [r[0] for r in conn.execute("SELECT DISTINCT audit_year FROM audit_officials ORDER BY 1")]
    offices = conn.execute("SELECT office, person, start_date, end_date, source_file, page_number FROM member_offices"
                           ).fetchall()
    rows = []
    for y in years:
        roster = conn.execute("SELECT name, title, source_file, page_number FROM audit_officials WHERE audit_year = ? "
                              "AND member_key IS NOT NULL ORDER BY line_no", (y,)).fetchall()
        for office, pat in _OFFICE_WORDS.items():
            board = {}
            for o, person, s, e, src, pg in offices:
                if o == office and s <= f"{y}-12-31" and (e is None or e > f"{y}-01-01"):
                    board.setdefault(person, (s, e, src, pg))
            listed = [(n, t, src, pg) for n, t, src, pg in roster if re.search(pat, t, re.I)]

            def same(person: str, name: str) -> bool:
                p, n = person.lower().replace(",", " ").split(), name.lower().replace(",", " ")
                return p[0].strip(".") in n and p[-1 if p[-1] not in ("iii", "jr.", "jr") else -2] in n

            missing = [p for p in board if not any(same(p, n) for n, *_ in listed)]
            extra = [x for x in listed if not any(same(p, x[0]) for p in board)]
            if not board or not (missing or extra):
                continue
            said_board = "; ".join(f"{p} {board[p][0]} to {board[p][1] or 'present'} ({cite(board[p][2], board[p][3])})"
                                   for p in board)
            said_audit = "; ".join(f"{n}: \"{cell(t, 90)}\" ({cite(src, pg)})" for n, t, src, pg in listed) or "nobody"
            rows.append((y, office, said_board, said_audit))
    if not rows:
        return ""
    return "\n".join([
        "\n### 8.6 The annual audits' officials schedules against the Board's own reorganization records\n",
        "For each audited year, who held each office according to the Board's minutes and resolutions, and who "
        "the auditor's \"Officials in Office\" schedule lists. Where they differ the schedule usually names only "
        "one of the year's office-holders, or dates a change to the election rather than the reorganization "
        "meeting. Both are quoted; neither is corrected.\n",
        table(["Year", "Office", "Board's records (from - to)", "Audit schedule says"], rows)])


_DOCKET = re.compile(r"\b([A-Z]{3})\s*-?\s*L\s*-?\s*(\d{3,6})\s*-\s*(\d{2})\b")
_VERSUS = re.compile(r"\s(?:vs?\.?|versus)\s")
_CAPTION_OPENING = re.compile(r"(?i)\b(?:matter(?:\s+of)?|pertaining\s+to|in\s+reference\s+to|regarding|concerning|"
                              r"entitled)\b[\s,:]*|/\s*")


def caption_party(before: str) -> str | None:
    """The party named first in the lawsuit caption that ends `before` (the text up to a docket number):
    'in the following matter, PB Nutclif Master, LLC. v. Township of Nutley Zoning Board, Docket No.' gives
    'PB Nutclif Master, LLC'. Without the caption's opening words in view (a caption carried over a page header),
    the capitalised words just before 'v.'."""
    flat = re.sub(r"\s+", " ", before)
    cuts = list(_VERSUS.finditer(flat))
    if not cuts:
        return None
    head = flat[:cuts[-1].start()]
    opens = list(_CAPTION_OPENING.finditer(head))
    if opens:
        party = head[opens[-1].end():]
    else:
        words = head.split()
        k = len(words)
        while k > 0 and len(words) - k < 6 and re.match(r"[A-Z&]", words[k - 1]):
            k -= 1
        party = " ".join(words[k:])
    party = party.strip(" ,.:;")
    return party if 2 <= len(party) <= 80 else None


def _party_labels(parties: list[str]) -> list[str]:
    """One label per party named in a docket's captions: an organisation keeps its fullest name ('PB Nutclif' and
    'PB Nutclif Master, LLC' are one), a private individual becomes '[private individual N]', numbered by first
    appearance, with spellings that differ by a scanning slip ('Saqib' / 'Sagib') counted as one person."""
    def key(p: str) -> str:
        return re.sub(r"(?:llc|inc|corp|co|lp|llp|pc)$", "", re.sub(r"[^a-z]", "", p.lower()))

    def is_org(p: str) -> bool:
        return bool(_ORG_WORDS.search(p) or (re.search(r"\b[A-Z]{2,}\b", p) and re.search(r"[a-z]", p)))

    orgs: list[str] = []      # fullest name of each organisation
    people: list[str] = []
    labels = []
    for p in parties:
        k = key(p)
        if is_org(p):
            for i, o in enumerate(orgs):
                if key(o).startswith(k) or k.startswith(key(o)):
                    orgs[i] = max(o, p, key=len)
                    break
            else:
                orgs.append(p)
            labels.append(("org", k))
            continue
        for i, q in enumerate(people, 1):
            if difflib.SequenceMatcher(None, q, k).ratio() >= 0.8:
                labels.append(("person", f"[private individual {i}]"))
                break
        else:
            people.append(k)
            labels.append(("person", f"[private individual {len(people)}]"))
    out = []
    for kind, v in labels:
        if kind == "person":
            out.append(v)
        else:
            out.append(next(o for o in orgs if key(o).startswith(v) or v.startswith(key(o))))
    return out


def docket_parties(conn: sqlite3.Connection) -> str:
    """Section 8.7: a Superior Court docket number that the Township's records caption with different parties."""
    found: dict[str, list[tuple[str, str, str, int]]] = defaultdict(list)
    for src, md, page, text in conn.execute(
            "SELECT p.source_file, f.meeting_date, p.page_number, p.text FROM pages p JOIN processed_files f USING "
            "(source_file) WHERE f.document_type IN ('agenda', 'resolution', 'minutes') AND (p.text LIKE '%Docket%' "
            f"OR p.text LIKE '%-L-%' OR p.text LIKE '%-L0%') AND {OWN_PAGE} AND p.source_file NOT IN (SELECT source_file FROM "
            "document_copies) ORDER BY f.meeting_date, p.source_file, p.page_number"):
        for m in _DOCKET.finditer(text):
            party = caption_party(text[max(0, m.start() - 220):m.start()])
            if party:
                found[f"{m.group(1)}-L-{int(m.group(2)):06d}-{m.group(3)}"].append((party, md or "", src, page))
    rows = []
    for docket, refs_all in sorted(found.items()):
        parties: dict[str, list[tuple[str, str, int]]] = defaultdict(list)
        for label, (_, md, src, page) in zip(_party_labels([r[0] for r in refs_all]), refs_all):
            parties[label].append((md, src, page))
        if len(parties) < 2:
            continue
        for label, refs in sorted(parties.items(), key=lambda kv: min(r[0] for r in kv[1])):
            dates = sorted({r[0] for r in refs})
            rows.append((docket, label, f"{dates[0]} to {dates[-1]}" if len(dates) > 1 else dates[0], len(refs),
                         "; ".join(cite(src, pg) for _, src, pg in refs[:3]) + (" …" if len(refs) > 3 else "")))
    if not rows:
        return ""
    return "\n".join([
        "\n### 8.7 One court docket number, different parties named\n",
        "Agendas, resolutions and minutes that cite the same Superior Court docket number but name a different "
        "first party in its caption. One of the captions is likely a clerical error; the records do not say which. "
        "Private individuals are numbered, not named (spelling variants of one name count as one person); the "
        "cited pages have the full text.\n",
        table(["Docket", "First party named", "Dates", "Pages", "Where (first three)"], rows)])


def conflict_note(conn: sqlite3.Connection, member: str, day: str, measure: str) -> str:
    """' — the records disagree: transcript=AYE certified=NAY (file p.N)' when the transcript and the signed form
    record this member's vote on this measure differently (RES 46-13, 2013-02-05: the form marks Rogers 'No', the
    transcript has 'COMMISSIONER ROGERS: Aye.'); the ledger keeps the signed form's mark."""
    row = conn.execute("SELECT raw_text, source_file, page_number FROM vote_exceptions WHERE reason = 'source_conflict' "
                       "AND commissioner = ? AND meeting_date = ? AND measure_id = ?", (member, day, measure)).fetchone()
    return f" — the records disagree: {row[0]} ({cite(row[1], row[2])})" if row else ""


def how_to_ask() -> str:
    return "\n".join([
        "## 11. Asking the agent\n",
        "```bash",
        "python boc_agent.py \"How did Commissioner Tucci vote on the Sirchie truck contract?\"",
        "python boc_agent.py \"When was Ordinance 3407 adopted, and by what vote?\"",
        "python boc_agent.py \"Who was Mayor on 2014-06-01?\"",
        "python boc_agent.py \"List every NAY vote by Commissioner Evans\"",
        "python eval_boc.py            # the ground-truth checks",
        "python report_boc.py          # rebuild this report",
        "```",
        "Every answer cites file and page with a verbatim quote, or shows the read-only SQL and its rows. "
        "Without a GOOGLE_API_KEY the agent runs in evidence mode: it returns the matching rows and quotes "
        "without a written summary.\n"])


def build(since: str, today: str) -> Path:
    OUT_DIR.mkdir(exist_ok=True)
    conn = readonly_conn()
    head = [f"# Nutley Board of Commissioners: knowledge report\n",
            f"Built {dt.datetime.now().isoformat(timespec='minutes')} from `data/boc.sqlite3`. Every figure is a "
            "count from the database; every row names its file and page; every quotation is verbatim. Where "
            "the record is silent the report says so. Full lists are in the CSV files beside this report.\n",
            "Contents: 1 What the database holds · 2 The commissioners · 3 Mayors and directors · 4 How the Board "
            f"votes · 5 Ordinances · 6 Money, contracts and interests · 7 Changes after {since} · 8 Inconsistencies "
            "in the Township's documents · 9 Records not online (OPRA) · 10 NJ law (verbatim) · 11 Asking the agent\n"]
    parts = [coverage(conn, today), members(conn), offices_timeline(conn), voting(conn), ordinances(conn, since),
             money(conn), since_section(conn, since, today), discrepancies(conn), missing_records(conn, today),
             law(conn), how_to_ask()]
    path = OUT_DIR / "boc_knowledge_report.md"
    path.write_text("\n".join(head) + "\n" + "\n\n".join(parts) + "\n", encoding="utf-8")
    conn.close()
    from report_business import build as build_business    # that module imports this one
    rows = readonly_conn()
    rows.row_factory = sqlite3.Row
    try:
        build_business(rows, today)
        rows.row_factory = None
        if _has(rows, "recurring_names") and rows.execute("SELECT 1 FROM recurring_names LIMIT 1").fetchone():
            from report_connections import build as build_connections
            build_connections(rows)
    finally:
        rows.close()
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--after", default="2026-11-05", help="start date for the 'what changed' section")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    a = ap.parse_args()
    p = build(a.after, a.today)
    print(p, p.stat().st_size, "bytes")
