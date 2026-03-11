from __future__ import annotations

from typing import List

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app: str


class ScoreBreakdownItem(BaseModel):
    label: str
    value: float
    contribution: float


class ExplainedScore(BaseModel):
    score: float
    tone: str
    reasons: List[str]
    breakdown: List[ScoreBreakdownItem]

