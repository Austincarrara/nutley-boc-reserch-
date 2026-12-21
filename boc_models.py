"""Pydantic v2 data models shared by the ingestion, storage and agent layers."""

from __future__ import annotations

import datetime as dt
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class DocumentType(str, Enum):
    AGENDA = "agenda"
    MINUTES = "minutes"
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
    OTHER = "other"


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
                    "text_match, ordinance_file_match, after_hearing, minutes_record, procedural, unidentified",
    )
    vote_basis: str = Field(
        default="",
        description="Evidence for the vote: certified_grid | transcript | minutes_summary",
    )

    @field_validator("commissioner")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class Citation(BaseModel):
    source_file: str
    page_number: int
    quote: str = Field(description="Verbatim text copied from the cited page")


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
