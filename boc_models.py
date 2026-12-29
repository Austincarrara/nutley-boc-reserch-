"""Pydantic v2 data models shared by the ingestion, storage and agent layers."""

from __future__ import annotations

import datetime as dt
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class DocumentType(str, Enum):
    AGENDA = "agenda"
    MINUTES = "minutes"
    # a machine transcript of a meeting recording catalogued in media_links (boc_media.py). Each page is one
    # timestamped segment. It is searchable and citable; it is not the Clerk's minutes and does not feed the vote ledger
    TRANSCRIPT = "transcript"
    ORDINANCE = "ordinance"
    RESOLUTION = "resolution"
    PROCLAMATION = "proclamation"
    BILL_LIST = "bill_list"
    REPORT = "report"
    ATTACHMENT = "attachment"
    # Township budget, audit, annual financial/debt statement, credit-rating report, affordable-housing
    # trust fund report or bid tally from the Township's finance pages (not tied to a meeting; undated).
    FINANCIAL = "financial"
    LAW = "law"  # official statute section or constitutional paragraph (boc_statutes.py)
    OUTSIDE = "outside_record"  # supplied by the user from outside the Township (boc_campaign.py); not verified
    # a news release the Township posted on nutleynj.org (boc_news.py): its own public statement, dated by its
    # 'Published on' line; not a Board record and carries no votes
    NEWS = "news"
    # the Planning Board's own agendas, minutes, resolutions and hearing papers (boc_planning.py), dated by the
    # Planning Board meeting: the Mayor and one commissioner sit on that board, but its votes are not the Board of
    # Commissioners' and never enter the vote ledger
    PLANNING_BOARD = "planning_board"
    # the Township's other boards' agendas, minutes and hearing papers (boc_boards.py): the Zoning Board of
    # Adjustment, the Historic Preservation Commission, the Rent Leveling Board and the Shade Tree Commission. The
    # file's title names the board. They are not the Board of Commissioners and never feed its counts or votes
    OTHER_BOARD = "other_board"
    # a page of the Township's own website (boc_site.py): the Board's roster and the mayors since 1912, each
    # commissioner's biography, the form of government; the Township's own statements, stored as text, undated
    TOWNSHIP_PAGE = "township_page"
    # a file posted on the Township's Public Notices or Bids pages (boc_site.py): annual meeting schedules, notices
    # of adopted ordinances, bid notices and results; dated only where the notice itself says so
    PUBLIC_NOTICE = "public_notice"
    OTHER = "other"


# Document types that are another public body's records, not the Board of Commissioners': kept out of the Board's
# meeting list, closed-session list, statute-citation counts and vote ledger
OTHER_BODY_TYPES: tuple[str, ...] = (DocumentType.PLANNING_BOARD.value, DocumentType.OTHER_BOARD.value)
OTHER_BODY_SQL = "(" + ", ".join(f"'{t}'" for t in OTHER_BODY_TYPES) + ")"
# Not the Board's own meeting records: the other bodies' records, and the Township website's pages and notices (a
# notice of an award repeats the resolution it announces, so counting both would count one citation twice)
NOT_BOARD_TYPES: tuple[str, ...] = OTHER_BODY_TYPES + (DocumentType.PUBLIC_NOTICE.value,
                                                      DocumentType.TOWNSHIP_PAGE.value)
NOT_BOARD_SQL = "(" + ", ".join(f"'{t}'" for t in NOT_BOARD_TYPES) + ")"


class VoteValue(str, Enum):
    AYE = "AYE"
    NAY = "NAY"
    ABSTAIN = "ABSTAIN"
    ABSENT = "ABSENT"


class Route(str, Enum):
    SQL_VOTES = "SQL_VOTES"
    RAG_DOCS = "RAG_DOCS"
    BOTH = "BOTH"


class DocumentMeta(BaseModel):
    """Metadata describing one source PDF."""

    source_file: str = Field(description="File name of the PDF as stored in data/pdfs")
    meeting_date: dt.date | None = None
    document_type: DocumentType = DocumentType.OTHER
    title: str = ""
    source_url: str | None = None
    meeting_id: str | None = None


class PageText(BaseModel):
    page_number: int = Field(ge=1, description="1-based physical PDF page")
    text: str
    ocr: bool = False


class ExtractedDocument(BaseModel):
    meta: DocumentMeta
    sha256: str
    pages: list[PageText]

    @property
    def full_text(self) -> str:
        return "\n".join(p.text for p in self.pages)


class Chunk(BaseModel):
    chunk_id: str
    text: str
    source_file: str
    page_number: int
    page_end: int
    meeting_date: str = ""  # ISO date or "" (Chroma metadata must be scalar)
    document_type: str
    section: str = ""
    measure_id: str = ""


class VoteRecord(BaseModel):
    source_file: str
    page_number: int
    meeting_date: dt.date | None
    measure_id: str
    measure_summary: str
    commissioner: str
    vote: VoteValue
    action: str = ""
    roll_call_seq: int = Field(description="Order of the roll call within the document (1-based)")
    measure_match: str = Field(
        default="",
        description="How measure_id was determined: certified_record, spoken, spoken_not_on_agenda, agenda_match, "
                    "text_match, ordinance_file_match, after_hearing, only_one_left, read_by_hand, minutes_record, "
                    "printed_in_notice, procedural, unidentified",
    )
    vote_basis: str = Field(
        default="",
        description="Evidence for the vote: certified_grid | transcript | minutes_summary | legal_notice",
    )

    @field_validator("commissioner")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class Citation(BaseModel):
    source_file: str
    page_number: int
    quote: str = Field(description="Verbatim text copied from the cited page")
    timestamp: str | None = Field(
        default=None, description="HH:MM:SS offset in the recording, required for a transcript citation")
    recording_url: str | None = Field(default=None, description="URL of the meeting recording")
    speaker: str | None = None
    speaker_basis: str | None = Field(
        default=None,
        description="unknown | automatic | self_named | minutes. Only self_named and minutes confirm the speaker.")


class Claim(BaseModel):
    statement: str
    citations: list[Citation] = Field(default_factory=list)
    sql_evidence: str | None = Field(
        default=None, description="A read-only SELECT whose result supports this claim"
    )


class DraftAnswer(BaseModel):
    """What the LLM must return: every claim carries evidence, or the answer refuses."""

    answer: str
    claims: list[Claim] = Field(default_factory=list)
    insufficient_evidence: bool = Field(
        default=False, description="True if the records do not contain the answer"
    )


class AuditResult(BaseModel):
    passed: bool
    problems: list[str] = Field(default_factory=list)
    lesson: str | None = Field(
        default=None, description="A concise reusable rule to avoid this failure next time"
    )


class AgentResponse(BaseModel):
    question: str
    route: Route
    answer: str
    claims: list[Claim]
    insufficient_evidence: bool
    sql_queries: list[str] = Field(default_factory=list)
    citation_failures: list[str] = Field(default_factory=list)
    audit: AuditResult | None = None
    attempts: int = 1
