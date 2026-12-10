import pytest
from unittest.mock import patch
from .conftest import auth_headers


VALID_TICKET = {"title": "Problema con impresora", "description": "No imprime desde esta mañana"}

_MOCK_MANUAL_FALLBACK = {
    "action": "manual_fallback",
    "reason": "LLM no disponible (test)",
    "suggestion": None,
    "prioridad_calculada": "pendiente_informacion",
    "preguntas_solicitante": None,
    "motivo_escalamiento": None,
    "llm_mode": "manual",
    "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None},
}

_MOCK_AUTO_CLASSIFIED = {
    "action": "auto_classified",
    "reason": "ok",
    "suggestion": {
        "categoria": "Hardware",
        "impacto": "alto",
        "urgencia": "alta",
        "prioridad_sugerida": "critica",
        "resumen": "Impresora sin funcionar",
        "justificacion": "ok",
        "respuesta_sugerida": "Se revisará",
        "requiere_revision": True,
        "informacion_insuficiente": False,
        "datos_faltantes": "",
        "confianza": "alta",
    },
    "prioridad_calculada": "critica",
    "preguntas_solicitante": None,
    "motivo_escalamiento": None,
    "llm_mode": "ai",
    "llm_metrics": {"latency_ms": 1500.0, "tokens_in": 500.0, "tokens_out": 230.0, "cost_clp": 0.47},
}


def _create_ticket(client, headers, body=None):
    """Helper: create ticket with mock classifier (manual_fallback keeps status=recibido)."""
    body = body or VALID_TICKET
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_MANUAL_FALLBACK):
        return client.post("/api/tickets", json=body, headers=headers)


def test_create_ticket_ok(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = _create_ticket(client, headers)
    assert r.status_code == 201
    data = r.json()
    assert data["ticket"]["title"] == VALID_TICKET["title"]
    assert data["ticket"]["status"] == "recibido"
    assert data["classification"]["action"] == "manual_fallback"


def test_create_ticket_persists(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r1 = _create_ticket(client, headers)
    assert r1.status_code == 201
    ticket_id = r1.json()["ticket"]["id"]

    r2 = client.get(f"/api/tickets/{ticket_id}", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["id"] == ticket_id


def test_create_ticket_title_max_length(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = _create_ticket(client, headers, {"title": "A" * 150, "description": "desc"})
    assert r.status_code == 201

    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_MANUAL_FALLBACK):
        r = client.post("/api/tickets", json={"title": "A" * 151, "description": "desc"}, headers=headers)
    assert r.status_code == 422


def test_create_ticket_description_max_length(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = _create_ticket(client, headers, {"title": "titulo", "description": "D" * 2000})
    assert r.status_code == 201

    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_MANUAL_FALLBACK):
        r = client.post("/api/tickets", json={"title": "titulo", "description": "D" * 2001}, headers=headers)
    assert r.status_code == 422


def test_create_ticket_empty_title(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_MANUAL_FALLBACK):
        r = client.post("/api/tickets", json={"title": "   ", "description": "desc"}, headers=headers)
    assert r.status_code == 422


def test_create_ticket_empty_description(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_MANUAL_FALLBACK):
        r = client.post("/api/tickets", json={"title": "titulo", "description": "  "}, headers=headers)
    assert r.status_code == 422


def test_create_ticket_unicode(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = _create_ticket(client, headers, {"title": "Falla señal WiFi", "description": "Área de producción sin conexión"})
    assert r.status_code == 201


def test_list_tickets_solicitante_sees_own(client, demo_users):
    headers1 = auth_headers(client, "sol@test.test")
    headers2 = auth_headers(client, "sol2@test.test")

    _create_ticket(client, headers1)
    _create_ticket(client, headers2, {"title": "Otro ticket", "description": "desc"})

    r = client.get("/api/tickets", headers=headers1)
    assert r.status_code == 200
    data = r.json()
    assert all(t["author_id"] == demo_users["solicitante"].id for t in data["items"])


def test_list_tickets_tecnico_sees_all(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    _create_ticket(client, headers_sol)
    r = client.get("/api/tickets", headers=headers_tec)
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_get_ticket_idor_blocked(client, demo_users):
    headers1 = auth_headers(client, "sol@test.test")
    headers2 = auth_headers(client, "sol2@test.test")

    r = _create_ticket(client, headers1)
    ticket_id = r.json()["ticket"]["id"]

    r2 = client.get(f"/api/tickets/{ticket_id}", headers=headers2)
    assert r2.status_code == 403


def test_get_ticket_not_found(client, demo_users):
    headers = auth_headers(client, "tec@test.test")
    r = client.get("/api/tickets/nonexistent-id", headers=headers)
    assert r.status_code == 404


def test_classify_ticket(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {
        "category": "hardware",
        "impact": "alto",
        "urgency": "alta",
        "summary": "Impresora sin funcionar",
        "initial_response": "Se revisará el hardware a la brevedad",
    }
    r2 = client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)
    assert r2.status_code == 201
    data = r2.json()
    assert data["calculated_priority"] == "critica"
    assert data["category"] == "hardware"


def test_classify_calculates_priority_in_backend(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {
        "category": "hardware",
        "impact": "bajo",
        "urgency": "media",
        "summary": "Resumen",
        "initial_response": "Respuesta",
    }
    r2 = client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)
    assert r2.status_code == 201
    # bajo + media = baja (no puede ser alterado por cliente)
    assert r2.json()["calculated_priority"] == "baja"


def test_classify_desconocido_returns_pendiente(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {
        "category": "otros",
        "impact": "desconocido",
        "urgency": "desconocido",
        "summary": "Falta info",
        "initial_response": "Se necesita más información",
    }
    r2 = client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)
    assert r2.status_code == 201
    assert r2.json()["calculated_priority"] == "pendiente_informacion"


def test_solicitante_cannot_classify(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {
        "category": "hardware",
        "impact": "alto",
        "urgency": "alta",
        "summary": "Resumen",
        "initial_response": "Respuesta",
    }
    r2 = client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_sol)
    assert r2.status_code == 403


def test_correct_classification(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {
        "category": "hardware",
        "impact": "alto",
        "urgency": "baja",
        "summary": "Resumen inicial",
        "initial_response": "Respuesta inicial",
    }
    client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)

    correction = {
        "impact": "medio",
        "urgency": "alta",
        "reason": "Se determinó mayor impacto tras inspección",
    }
    r2 = client.put(f"/api/tickets/{ticket_id}/review", json=correction, headers=headers_tec)
    assert r2.status_code == 200
    # medio + alta = alta
    assert r2.json()["calculated_priority"] == "alta"


def test_history_recorded(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {"category": "hardware", "impact": "alto", "urgency": "alta", "summary": "s", "initial_response": "r"}
    client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)

    r2 = client.get(f"/api/tickets/{ticket_id}/history", headers=headers_tec)
    assert r2.status_code == 200
    assert len(r2.json()) >= 1


def test_history_blocked_for_solicitante(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    r2 = client.get(f"/api/tickets/{ticket_id}/history", headers=headers_sol)
    assert r2.status_code == 403


def test_duplicate_classify_returns_409(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")

    r = _create_ticket(client, headers_sol)
    ticket_id = r.json()["ticket"]["id"]

    review = {"category": "hardware", "impact": "alto", "urgency": "alta", "summary": "s", "initial_response": "r"}
    client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)

    r2 = client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)
    assert r2.status_code == 409


def test_auto_classification_creates_ticket_with_response(client, demo_users):
    """POST /api/tickets returns TicketCreateResponse with ticket + classification."""
    headers = auth_headers(client, "sol@test.test")
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_MOCK_AUTO_CLASSIFIED):
        r = client.post("/api/tickets", json=VALID_TICKET, headers=headers)
    assert r.status_code == 201
    data = r.json()
    assert "ticket" in data
    assert "classification" in data
    assert data["ticket"]["is_auto_classified"] is True
    assert data["ticket"]["status"] == "clasificado"
    assert data["classification"]["action"] == "auto_classified"
    assert data["classification"]["prioridad_calculada"] == "critica"
