"""The extraction contract. Everything downstream reads this schema."""
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ExtractedItem(BaseModel):
    type: Literal["task", "event", "commitment"]
    title: str = Field(description="Short imperative title, e.g. 'Submit DS assignment'")
    owner: Literal["me", "other", "unknown"] = Field(
        description="Who must act. 'me' only if the email clearly addresses the mailbox owner."
    )
    date_phrase: Optional[str] = Field(
        None, description="The date/time wording copied from the email, verbatim. Null if none."
    )
    interpretation: Literal["explicit", "inferred", "uncertain"]
    change: Literal["new", "update", "cancel"] = "new"
    evidence: str = Field(description="Exact quote from the email supporting this item. Copy, don't paraphrase.")
    confidence: float = Field(ge=0, le=1)


class ExtractionResult(BaseModel):
    actionable: bool
    items: list[ExtractedItem] = []


class Email(BaseModel):
    id: str
    thread_id: str = ""
    sender: str = ""
    subject: str = ""
    sent_at: str  # ISO 8601 with offset
    body: str     # raw text or html
