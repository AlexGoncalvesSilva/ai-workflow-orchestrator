import json
import time
from typing import Any

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

from app.config import settings


def _call_openai_compatible(
    event_type: str, source: str, payload: dict[str, Any]
) -> str:
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY não configurada no .env.")

    client_kwargs: dict[str, Any] = {
        "api_key": settings.llm_api_key,
        "timeout": settings.llm_timeout_seconds,
    }
    if settings.llm_base_url:
        client_kwargs["base_url"] = settings.llm_base_url

    client = OpenAI(**client_kwargs)

    prompt = (
        "Você é um assistente de triagem de eventos em um orquestrador de workflows.\n"
        f"Evento: {event_type}\n"
        f"Origem: {source}\n"
        f"Payload: {json.dumps(payload, ensure_ascii=False)}\n\n"
        "Gere um resumo objetivo em 1 ou 2 frases indicando o problema principal e a urgência."
    )

    last_error: Exception | None = None
    for attempt in range(1, settings.llm_max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=settings.llm_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            content = response.choices[0].message.content
            return content.strip() if content else "Resumo vazio retornado pelo modelo."
        except (APITimeoutError, APIConnectionError, APIStatusError) as exc:
            last_error = exc
            if isinstance(exc, APIStatusError) and exc.status_code not in (
                429,
                500,
                502,
                503,
                504,
            ):
                raise
            if attempt < settings.llm_max_retries:
                time.sleep(2 ** (attempt - 1))  # Backoff exponencial: 1s, 2s, 4s...

    raise RuntimeError(
        f"Falha ao chamar o LLM após {settings.llm_max_retries} tentativas: {last_error}"
    )


def analyze_event(event_type: str, source: str, payload: dict[str, Any]) -> str:
    """Processa o evento recebido em modo 'mock' ou via provedor OpenAI-compatible."""
    mode = settings.llm_mode.lower()

    if mode == "mock":
        subject = payload.get("subject", "sem assunto")
        priority = payload.get("priority", "normal")
        return (
            f"[MOCK AI] Evento '{event_type}' recebido de '{source}'. "
            f"Assunto: '{subject}' | Prioridade: {priority}."
        )

    if mode in ("openai", "gemini"):
        return _call_openai_compatible(event_type, source, payload)

    raise NotImplementedError(f"LLM_MODE '{settings.llm_mode}' ainda não suportado.")