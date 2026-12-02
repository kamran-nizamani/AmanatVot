from typing import Literal
from pydantic import BaseModel, Field


class VoterDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=500)


class VoterQueueItem(BaseModel):
    voter_id: str
    user_id: str
    full_name: str
    email: str
    voter_identifier: str
    status: str
    submitted_at: str
    reviewed_at: str | None


class AdminSummary(BaseModel):
    total_voters: int
    pending_voters: int
    approved_voters: int
    rejected_voters: int
