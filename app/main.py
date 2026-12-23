import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from sqlmodel import Session, select

from app.config import settings
from app.database import create_db_and_tables, get_session
from app.models import WorkflowRun
from app.schemas import WebhookPayload, WorkflowResponse
from app.security import verify_api_key
from app.services.llm_service import analyze_event


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "env": settings.app_env,
        "llm_mode": settings.llm_mode,
    }


@app.post(
    "/webhooks/ingest",
    response_model=WorkflowResponse,
    tags=["Webhooks"],
    dependencies=[Depends(verify_api_key)],
)
def ingest_webhook(
    data: WebhookPayload,
    session: Session = Depends(get_session),
) -> WorkflowResponse:
    existing = session.exec(
        select(WorkflowRun).where(WorkflowRun.event_id == data.event_id)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Event '{data.event_id}' already exists.",
        )

    summary = analyze_event(data.event_type, data.source, data.payload)
    run = WorkflowRun(
        event_id=data.event_id,
        event_type=data.event_type,
        source=data.source,
        payload_json=json.dumps(data.payload),
        status="accepted",
        summary=summary,
    )
    session.add(run)
    session.commit()
    session.refresh(run)

    return WorkflowResponse(
        event_id=run.event_id,
        status=run.status,
        summary=run.summary,
        received_at=run.created_at,
    )


@app.get(
    "/runs",
    response_model=list[WorkflowRun],
    tags=["Runs"],
    dependencies=[Depends(verify_api_key)],
)
def list_runs(session: Session = Depends(get_session)) -> list[WorkflowRun]:
    return list(
        session.exec(select(WorkflowRun).order_by(WorkflowRun.created_at.desc())).all()
    )


@app.get(
    "/runs/{event_id}",
    response_model=WorkflowRun,
    tags=["Runs"],
    dependencies=[Depends(verify_api_key)],
)
def get_run(event_id: str, session: Session = Depends(get_session)) -> WorkflowRun:
    run = session.exec(
        select(WorkflowRun).where(WorkflowRun.event_id == event_id)
    ).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run with event_id '{event_id}' not found.",
        )
    return run