"""What was said and written at each abstention and each vote against (table ``vote_words``).

A signed vote form shows an X beside "Abstain" and nothing more. The reason, where one was given, is in the transcript: in
the member's answer to the clerk's call, in something the member said while the measure was being discussed, or in what
somebody told the member ("You have to abstain to that"). For every NAY and ABSTAIN in the vote ledger this module
collects those words, each with its file and page:

  answer                the member's answer at the roll call
  said before           what the member said about abstaining, or about a conflict, before the roll call
  said to the member    what somebody else said about the member abstaining
  minutes               the clerk's own sentence, where the minutes are a summary and not a transcript
  form                  what the clerk typed on the signed form

``reason`` is 1 where the words say why. The words are the records'. Nothing here says whether a member had to abstain, or
had to say why.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from boc_members import ALL_KEYS
from boc_votes import RollCall, RollEntry, Turn, parse_transcript_rollcalls, split_sittings, to_turns

log = logging.getLogger("boc.words")

ABSTAINS = re.compile(r"(?i)\babst[ae]i?n\w*|\brecus\w*|\bconflict\b|\bexcus(?:e|ing)\s+myself\b|\bI\s+can(?:'t|not)\s+vote\b|"
                      r"\bI(?:'m|'ll|\s+am|\s+will)?\s+not\s+(?:be\s+|going\s+to\s+)?vot(?:e|ing)\b")
# A vote against, and the words a member argues it with: the plainest first
_NO = re.compile(r"(?i)\bvot(?:e|ed|ing)\s+(?:no|nay|against)\b|\bmy\s+vote\s+is\s+no\b|\b(?:can(?:'t|not)|not|before\s+I\s+can\s+ever)\s+"
                 r"(?:currently\s+)?(?:be\s+)?(?:support\w*|in\s+favor|in\s+a\s+position)\b|\bdisagree\w*|\boppos\w+")
AGAINST = re.compile(_NO.pattern + r"|\bagainst\b|\bbecause\b|\bprocedur\w+")
# Words that say why
REASON = re.compile(r"(?i)\bbecause\b|\bconfl[il]+[ei]*cts?\b|\bcounsel\b|\b(?:I'?m|I\s+am)\s+a\s+member\b|\bbusiness(?:es)?\b|"
                    r"\b(?:was|were|am|being|been)\s+absent\b|\b(?:wasn'?t|was\s+not|weren'?t)\s+(?:here|there|present|at)\b|\bmissed\b|\brelative\b|"
                    r"\brepresents?\b|\bprior\s+to\s+me\b|\bhave\s+a\s+store\b|\bsafe\s+side\b|\bstatute\b|\bnot\s+seen\b|"
                    r"\bdidn'?t\s+see\b|\bprocedur\w+")
# Someone telling a member to abstain, not the clerk repeating the answer ('Commissioner Rogers, you're abstaining')
_TOLD = re.compile(r"(?i)\b(?:have|has|need|needs|ought)\s+to\b|\bshould\b|\bmust\b|\bcan(?:'t|not)\b")
# Where a presiding member's answer ends and the next item begins ('Abstain. Moving on to resolutions.')
_NEXT_ITEM = re.compile(r"(?i)\bW\s?HEREAS\b|\bbe\s+it\s+(?:further\s+)?resolved\b|\bmoving\s+on\b|\bthat'?s\s+it\s+for\b|"
                        r"\bresolutions?\s+from\b|\b(?:deputy\s+mayor|mayor|commissioner)\s+\w+\?\s*$|\bnext\s+(?:is|item|we)\b")
_MEMBER = re.compile(r"^(?:DEPUTY\s+MAYOR|MAYOR|COMMISSIONER|MR\.|MRS\.|MS\.)\s+(?:[A-Z]+\s+)*?([A-Z]+)(?:\s+(?:III|JR\.?))?$")
_CLERK = re.compile(r"CLERK")
_ANY_MEMBER = re.compile(r"(?i)\b(?:" + "|".join(ALL_KEYS) + r")\b")
_NUMBER = re.compile(r"(\d+)[A-Z]?-\d{2}$|ORD (\d{3,5})")


@dataclass
class Sitting:
    source_file: str
    turns: list[Turn]
    calls: list[RollCall]


def surname(speaker: str) -> str:
    m = _MEMBER.match(speaker.strip().upper())
    return m.group(1) if m else ""


def _tidy(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _answer(text: str, limit: int = 600) -> str:
    """The member's answer without the business that follows it: up to the last sentence that votes, or that says why
    right after the vote ('I abstain. I do some business with ...')."""
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z\"'(])", _tidy(text))
    keep = 1
    for i, part in enumerate(parts):
        if _NEXT_ITEM.search(part):
            break
        if ABSTAINS.search(part) or AGAINST.search(part) or REASON.search(part) and i <= keep + 1:
            keep = i + 1
    said = " ".join(parts[:keep])
    return said if len(said) <= limit else _sentences(said, limit)


def _sentences(text: str, limit: int = 420, rx: re.Pattern = ABSTAINS) -> str:
    """The sentences around the first word about abstaining, whole where they fit in ``limit`` characters."""
    text = _tidy(text)
    m = rx.search(text)
    if not m or len(text) <= limit:
        return text[:limit].rstrip() + ("…" if len(text) > limit else "")
    cuts = [0] + [e.end() for e in re.finditer(r"[.?!]\s+(?=[A-Z\"'])", text)] + [len(text)]
    k = max(i for i, c in enumerate(cuts) if c <= m.start())
    lo, hi = k, k + 1
    while True:
        grew = False
        if hi < len(cuts) - 1 and cuts[hi + 1] - cuts[lo] <= limit:
            hi, grew = hi + 1, True
        if lo > 0 and cuts[hi] - cuts[lo - 1] <= limit:
            lo, grew = lo - 1, True
        if not grew:
            break
    piece = text[cuts[lo]:cuts[hi]].strip()
    if len(piece) > limit:                              # one very long sentence
        at = m.start() - cuts[lo]
        a = max(0, at - limit // 2)
        piece = ("…" if a else "") + piece[a:a + limit].strip() + ("…" if a + limit < len(piece) else "")
    return ("… " if lo else "") + piece + (" …" if hi < len(cuts) - 1 else "")


def _names(words: str, measure: str) -> bool:
    """Do the words name the measure by its number ('on 379-25', 'Resolution 23-13', 'Ordinance 3364')?"""
    m = _NUMBER.search(measure)
    return bool(m and re.search(rf"\b{m.group(1) or m.group(2)}(?!\d)", words))


def _entry(s: Sitting, member: str, page: int, vote: str) -> tuple[RollCall, RollEntry] | None:
    """The roll call and the answer behind a spoken vote: the member's answer of that value on that page."""
    for rc in s.calls:
        if rc.attendance:
            continue
        for e in rc.entries:
            if e.name.upper() == member and e.page == page and e.value is not None and e.value.value == vote:
                return rc, e
    return None


def spoken_words(s: Sitting, member: str, page: int, vote: str, measure: str, alone: bool) -> list[tuple[str, str, str, int]]:
    """(kind, speaker, words, page) for one spoken vote.

    ``alone``: the member voted this way on nothing else that day but old minutes, so that whatever the member said about
    abstaining earlier in the meeting was about this measure. Otherwise only the words of the discussion between the
    roll call before and this one count, and earlier words that name the measure's number."""
    got = _entry(s, member, page, vote)
    if got is None:
        return []
    rc, e = got
    out = [("answer", s.turns[e.at].speaker if 0 <= e.at < len(s.turns) else member, _answer(e.full or e.raw), e.page)]
    before = max((c.end for c in s.calls if c.end <= rc.start and c.end >= 0), default=0)
    answered = {x.at for c in s.calls for x in c.entries}
    for i, t in enumerate(s.turns[:max(rc.end, 0)]):
        near, who = i >= before, surname(t.speaker)
        rx = AGAINST if vote == "NAY" and near and who == member else ABSTAINS
        if i in answered or not rx.search(t.text):
            continue
        if who == member:
            if near or alone or _names(t.text, measure):
                best = _NO if vote == "NAY" and _NO.search(t.text) else rx
                out.append(("said before" if i < e.at or e.at < 0 else "answer", t.speaker,
                            _sentences(t.text, 700 if vote == "NAY" else 420, best), t.page))
        elif near and _TOLD.search(t.text) and (
                re.search(rf"(?i)\b{member}\b", t.text) or
                # 'Excuse me, no. You have to abstain to that': 'you' is this member unless the words name another
                (who or _CLERK.search(t.speaker)) and re.search(r"(?i)\byou\b", t.text) and not _ANY_MEMBER.search(t.text)):
            out.append(("said to the member", t.speaker or "(not named)", _sentences(t.text), t.page))
    return out


def summary_words(text: str, member: str, measure: str) -> str:
    """The clerk's sentence about a member's abstention or vote against in typed minutes; '' when the minutes only list the
    name under a heading."""
    text = _tidy(text)
    for m in re.finditer(r"[^.]*\b(?:abstain\w*|recus\w*|voted\s+(?:no|nay)|opposed|nays?)\b[^.]*(?:\.|$)", text, re.I):
        if re.search(rf"(?i)\b{member}\b", m.group(0)):
            return m.group(0).strip()[:420]
    return ""


def _sittings(conn: sqlite3.Connection, source_file: str, cache: dict[str, dict[str, Sitting]]) -> dict[str, Sitting]:
    """The transcript's sittings by ISO date, cut into turns and roll calls."""
    if source_file not in cache:
        from boc_ingest import _pages_from_db                          # here, not above: boc_ingest imports this module
        row = conn.execute("SELECT meeting_date, COALESCE(title, '') FROM processed_files WHERE source_file = ?",
                           (source_file,)).fetchone()
        day = dt.date.fromisoformat(row[0]) if row and row[0] else None
        out: dict[str, Sitting] = {}
        for d, pages in split_sittings(_pages_from_db(conn, source_file), day, row[1] if row else ""):
            if d is not None:
                out[d.isoformat()] = Sitting(source_file, to_turns(pages), parse_transcript_rollcalls(pages))
        cache[source_file] = out
    return cache[source_file]


def rebuild(conn: sqlite3.Connection) -> dict[str, int]:
    """Collect the words for every NAY and ABSTAIN now in the ledger."""
    votes = conn.execute("SELECT meeting_date, measure_id, commissioner, vote, vote_basis, source_file, page_number FROM votes "
                         "WHERE vote IN ('NAY', 'ABSTAIN') AND action <> 'superseded' ORDER BY meeting_date, id").fetchall()
    spoken: dict[tuple, list[tuple[str, int, str]]] = defaultdict(list)
    for day, mid, who, vote, src, page in conn.execute(
            "SELECT meeting_date, measure_id, commissioner, vote, source_file, page_number FROM spoken_votes"):
        spoken[(day, mid, who)].append((src, page, vote))
    several = defaultdict(set)
    for day, mid, who, *_ in votes:
        if mid != "MINUTES":
            several[(day, who)].add(re.sub(r"^(?:HEARING|READING|AMEND) ", "", mid))
    cache: dict[str, dict[str, Sitting]] = {}
    rows, bare = [], 0
    for day, mid, who, vote, basis, src, page in votes:
        found: list[tuple[str, str, str, int, str]] = []
        alone = len(several[(day, who)]) == 1 and mid != "MINUTES"
        places = [(src, page, vote)] if basis == "transcript" else spoken.get((day, mid, who), [])
        for s_src, s_page, s_vote in places:
            sit = _sittings(conn, s_src, cache).get(day)
            if sit is not None:
                found += [(*w, s_src) for w in spoken_words(sit, who, s_page, s_vote, mid, alone)]
        if basis == "minutes_summary":
            text = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (src, page)).fetchone()
            words = summary_words(text[0], who, mid) if text else ""
            if words:
                found.append(("minutes", "the minutes", words, page, src))
        for raw, n_src, n_page in conn.execute(
                "SELECT raw_text, source_file, page_number FROM vote_exceptions WHERE reason = 'clerk_note' AND meeting_date = ? "
                "AND measure_id = ? AND (commissioner = ? OR commissioner IS NULL)", (day, mid, who)):
            if ABSTAINS.search(raw or "") or re.search(rf"(?i)\b{who}\b", raw or ""):
                found.append(("form", "the clerk", _tidy(raw), n_page, n_src))
        bare += not found
        seen: set[tuple[str, str]] = set()             # a form filed twice carries the clerk's note twice
        for kind, speaker, words, f_page, f_src in found:
            if words and (kind, words) not in seen:
                seen.add((kind, words))
                why = bool(REASON.search(words)) and "indiscernible" not in words or vote == "NAY" and kind == "said before"
                rows.append((day, mid, who, vote, kind, speaker, words, int(why), f_src, f_page))
    with conn:
        conn.execute("DELETE FROM vote_words")
        conn.executemany("INSERT OR IGNORE INTO vote_words (meeting_date, measure_id, commissioner, vote, kind, speaker, words, "
                         "reason, source_file, page_number) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return {"votes": len(votes), "votes_without_words": bare, "quotes": conn.execute("SELECT COUNT(*) FROM vote_words").fetchone()[0],
            "votes_with_a_reason": conn.execute("SELECT COUNT(*) FROM (SELECT DISTINCT meeting_date, measure_id, commissioner "
                                                "FROM vote_words WHERE reason = 1)").fetchone()[0]}


if __name__ == "__main__":
    from boc_db import connect

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(rebuild(connect()))
