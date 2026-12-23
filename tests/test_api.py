from fastapi.testclient import TestClient


def test_health_check_is_public(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_protected_routes_require_api_key(client: TestClient):
    assert client.get("/runs").status_code == 401
    assert client.get("/runs/evt_999").status_code == 401
    assert (
        client.post(
            "/webhooks/ingest",
            json={
                "event_id": "evt_unauth",
                "event_type": "ticket.created",
                "source": "zendesk",
                "payload": {},
            },
        ).status_code
        == 401
    )


def test_protected_routes_reject_wrong_api_key(client: TestClient):
    response = client.get("/runs", headers={"X-API-Key": "chave-errada"})
    assert response.status_code == 401


def test_ingest_list_and_get_run(
    client: TestClient, auth_headers: dict[str, str]
):
    payload = {
        "event_id": "evt_test_001",
        "event_type": "ticket.created",
        "source": "zendesk",
        "payload": {"subject": "Erro no login", "priority": "high"},
    }

    # 1. Ingestão válida
    res_post = client.post("/webhooks/ingest", json=payload, headers=auth_headers)
    assert res_post.status_code == 200
    body = res_post.json()
    assert body["event_id"] == "evt_test_001"
    assert body["status"] == "accepted"

    # 2. Listagem
    res_list = client.get("/runs", headers=auth_headers)
    assert res_list.status_code == 200
    runs = res_list.json()
    assert len(runs) == 1
    assert runs[0]["event_id"] == "evt_test_001"

    # 3. Busca por event_id
    res_get = client.get("/runs/evt_test_001", headers=auth_headers)
    assert res_get.status_code == 200
    assert res_get.json()["source"] == "zendesk"


def test_duplicate_event_returns_409(
    client: TestClient, auth_headers: dict[str, str]
):
    payload = {
        "event_id": "evt_dup_001",
        "event_type": "ticket.created",
        "source": "zendesk",
        "payload": {"subject": "Duplicado"},
    }
    first = client.post("/webhooks/ingest", json=payload, headers=auth_headers)
    assert first.status_code == 200

    second = client.post("/webhooks/ingest", json=payload, headers=auth_headers)
    assert second.status_code == 409


def test_get_nonexistent_run_returns_404(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get("/runs/nao_existe", headers=auth_headers)
    assert response.status_code == 404