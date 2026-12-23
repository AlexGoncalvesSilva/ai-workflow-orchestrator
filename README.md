# AI Workflow Orchestrator

A production-oriented backend service built with **FastAPI**, **SQLModel**, and an **OpenAI-compatible LLM architecture** to ingest webhook events, persist execution history, and generate automated event summaries with resilience (timeouts and exponential backoff retries).

## Key Features

- **Webhook Ingestion & Idempotency:** Accepts webhook events via `POST /webhooks/ingest` and prevents duplicate processing using unique `event_id` checks (`409 Conflict`).
- **API Key Authentication:** Protects operational endpoints (`X-API-Key` header) using FastAPI `Security` dependencies, while keeping `/health` public for monitoring.
- **Persistent Run History:** Stores and queries execution records via SQLModel/SQLite (`GET /runs` and `GET /runs/{event_id}`).
- **Decoupled AI Service Layer (Strategy Pattern):** Isolates LLM logic inside `app/services/llm_service.py`, supporting:
  - `mock` mode for local development and CI/CD without external API costs.
  - Any **OpenAI-compatible** provider (OpenAI, Google Gemini, etc.) by switching environment variables.
- **Resilience:** Built-in request timeouts and **exponential backoff retries** for transient provider failures (`429`, `500`, `502`, `503`, `504`).
- **Automated Testing:** Full `pytest` suite using an isolated **in-memory SQLite** database via dependency overrides.

## Project Structure

```text
ai-workflow-orchestrator/
├── app/
│   ├── services/
│   │   ├── __init__.py
│   │   └── llm_service.py   # LLM integration (mock + OpenAI-compatible with retries)
│   ├── __init__.py
│   ├── config.py            # Environment settings (Pydantic Settings)
│   ├── database.py          # SQLite engine & session management
│   ├── main.py              # FastAPI routes & lifespan setup
│   ├── models.py            # SQLModel database schema
│   ├── schemas.py           # Request/response Pydantic models
│   └── security.py          # API key authentication middleware
├── tests/
│   ├── conftest.py          # In-memory DB fixtures & TestClient
│   └── test_api.py          # Endpoint, auth, idempotency & CRUD tests
├── .env.example
├── pyproject.toml
└── pytest.ini
```

## Getting Started

### 1. Clone and set up virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install fastapi uvicorn sqlmodel pydantic-settings openai pytest httpx
```

### 3. Configure environment variables

Copy `.env.example` to `.env`:

```env
API_KEY=dev-secret-key
DATABASE_URL=sqlite:///./orchestrator.db

# LLM Mode: mock | openai | gemini
LLM_MODE=mock
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=gpt-4o-mini
LLM_TIMEOUT_SECONDS=15
LLM_MAX_RETRIES=3
```

**Using Google Gemini (OpenAI-compatible endpoint):**
```env
LLM_MODE=gemini
LLM_API_KEY=your-gemini-api-key
LLM_BASE_URL=[https://generativelanguage.googleapis.com/v1beta/openai/](https://generativelanguage.googleapis.com/v1beta/openai/)
LLM_MODEL=gemini-2.5-flash
```

### 4. Run the API

```bash
uvicorn app.main:app --reload
```

Interactive documentation is available at `http://127.0.0.1:8000/docs`. Click **Authorize** and enter your `API_KEY` (`dev-secret-key` by default).

## Usage Example

### Ingest a Webhook Event (`POST /webhooks/ingest`)

```bash
curl -X POST "[http://127.0.0.1:8000/webhooks/ingest](http://127.0.0.1:8000/webhooks/ingest)" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-secret-key" \
  -d '{
    "event_id": "evt_1001",
    "event_type": "support.ticket.created",
    "source": "zendesk",
    "payload": {
      "subject": "Payment failed on checkout",
      "priority": "high"
    }
  }'
```

**Example Response (`200 OK`):**

```json
{
  "event_id": "evt_1001",
  "event_type": "support.ticket.created",
  "source": "zendesk",
  "status": "completed",
  "ai_summary": "[MOCK AI] Evento 'support.ticket.created' recebido de 'zendesk'. Assunto: 'Payment failed on checkout' | Prioridade: high."
}
```

## Running Tests

```bash
pytest -v
```

Covers:
- Public health check (`/health`)
- API key enforcement (`401 Unauthorized`)
- Webhook ingestion, listing, and lookup by `event_id`
- Duplicate event protection (`409 Conflict`)
- Missing resource handling (`404 Not Found`)

## Roadmap

- [ ] Structured JSON outputs from the LLM (category, urgency score, recommended action)
- [ ] Outgoing webhook dispatch (`WEBHOOK_DEST_URL`)
- [ ] Containerization with `Dockerfile` and `docker-compose.yml`