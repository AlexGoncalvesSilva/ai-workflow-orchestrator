from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class WorkflowRun(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    event_id: str = Field(index=True, unique=True)
    event_type: str
    source: str
    payload_json: str
    status: str = Field(default="accepted")
    summary: str = Field(default="")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))