from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class WebhookPayload(BaseModel):
    event_id: str = Field(..., description="Unique identifier for the event")
    event_type: str = Field(..., examples=["ticket.created", "lead.qualified"])
    source: str = Field(default="external", examples=["zendesk", "stripe"])
    payload: dict[str, Any] = Field(default_factory=dict)


class WorkflowResponse(BaseModel):
    event_id: str
    status: str
    summary: str
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )