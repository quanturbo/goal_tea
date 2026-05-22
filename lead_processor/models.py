from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class LeadApplication:
    name: str
    email: str
    phone: str
    company: str
    message: str
    budget: int
    source: str
    raw_payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class LeadClassification:
    label: str
    score: int
    reasons: list[str]


@dataclass(slots=True)
class ProcessedLead:
    application: LeadApplication
    summary: str
    classification: str
    score: int
    reasons: list[str]
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    id: int | None = None
    notification_status: str = "pending"
    notification_error: str = ""
