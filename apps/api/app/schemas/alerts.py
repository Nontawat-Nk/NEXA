from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class AlertRuleCreate(BaseModel):
    rule_name: str
    scope_type: str
    scope_ref: str
    condition_json: Dict[str, Any]
    channel: str


class AlertRuleResponse(BaseModel):
    id: int
    rule_name: str
    scope_type: str
    scope_ref: str
    condition_json: Dict[str, Any]
    channel: str
    is_enabled: bool = True


class AlertEventResponse(BaseModel):
    id: int
    severity: str
    title: str
    body: str
    fired_at: str


class WatchlistResponse(BaseModel):
    id: int
    name: str
    items: List[str] = Field(default_factory=list)
