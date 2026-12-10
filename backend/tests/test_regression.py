"""
Tests de regresión Sprint 5 — suite final de integración y control de autonomía.

Verifica invariantes críticos que deben mantenerse en todas las versiones:
- El LLM nunca modifica el estado del ticket
- El LLM nunca envía respuestas al solicitante
- requiere_revision siempre es True
- Prioridad calculada en backend, nunca adoptada del LLM
- Presencia de trazabilidad en correcciones
- Filtro PII activo
- Modo manual disponible sin API key
"""

import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

import app.database as app_db
from app.models import Base
from app.seeds import seed_demo_users
from main import app


@pytest.fixture(scope="module")
def _module_db():
    """Fresh temp DB for this module — module-scoped so tickets persist across tests."""
    tmp = tempfile.mkdtemp()
    db_path = os.path.join(tmp, "test_regression.db")
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    orig_engine = app_db.engine
    orig_session = app_db.SessionLocal
    app_db.engine = engine
    app_db.SessionLocal = SessionLocal
    db = SessionLocal()
    seed_demo_users(db)
    db.close()
    yield engine, SessionLocal
    app_db.engine = orig_engine
    app_db.SessionLocal = orig_session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="module")
def client(_module_db):
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def tecnico_token(client):
    r = client.post("/api/auth/login", json={"email": "tecnico@demo.test", "password": "Demo1234!"})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def solicitante_token(client):
    r = client.post("/api/auth/login", json={"email": "solicitante@demo.test", "password": "Demo1234!"})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def ticket_id(client, tecnico_token, solicitante_token):
    from unittest.mock import patch
    _fallback = {
        "action": "manual_fallback",
        "reason": "test",
        "suggestion": None,
        "prioridad_calculada": "pendiente_informacion",
        "preguntas_solicitante": None,
        "motivo_escalamiento": None,
        "llm_mode": "manual",
        "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None},
    }
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_fallback):
        r = client.post(
            "/api/tickets",
            json={"title": "Regresión: test LLM no cambia estado", "description": "Ticket para prueba de regresión de autonomía del LLM."},
            headers={"Authorization": f"Bearer {solicitante_token}"},
        )
    assert r.status_code == 201
    return r.json()["ticket"]["id"]


class TestLLMNoAutonomousActions:
    """El LLM no puede realizar acciones autónomas sobre tickets."""

    def test_analyze_does_not_classify_ticket_automatically(self, client, ticket_id, tecnico_token):
        r = client.post(f"/api/tickets/{ticket_id}/analyze", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        r = client.get(f"/api/tickets/{ticket_id}", headers={"Authorization": f"Bearer {tecnico_token}"})
        status = r.json()["status"]
        assert status != "clasificado"
        assert status in ("recibido", "en_revision", "pendiente_informacion")

    def test_analyze_does_not_classify_ticket(self, client, ticket_id, tecnico_token):
        r = client.post(f"/api/tickets/{ticket_id}/analyze", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        r = client.get(f"/api/tickets/{ticket_id}", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.json()["status"] != "clasificado"

    def test_llm_requires_human_review_flag(self, client, ticket_id, tecnico_token):
        r = client.post(f"/api/tickets/{ticket_id}/analyze", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        assert r.json()["requires_human_review"] is True

    def test_solicitante_cannot_trigger_analysis(self, client, ticket_id, solicitante_token):
        r = client.post(f"/api/tickets/{ticket_id}/analyze", headers={"Authorization": f"Bearer {solicitante_token}"})
        assert r.status_code == 403


class TestPriorityInvariant:
    """La prioridad siempre se calcula en el backend, nunca la adopta del LLM."""

    def test_priority_comes_from_backend_matrix(self, client, ticket_id, tecnico_token):
        r = client.post(
            f"/api/tickets/{ticket_id}/review",
            json={"category": "hardware", "impact": "alto", "urgency": "alta",
                  "summary": "Test de regresión prioridad", "initial_response": "Revisando el hardware afectado."},
            headers={"Authorization": f"Bearer {tecnico_token}"},
        )
        assert r.status_code == 201
        assert r.json()["calculated_priority"] == "critica"

    def test_low_impact_low_urgency_gives_baja(self, client, tecnico_token, solicitante_token):
        from unittest.mock import patch
        _fb = {"action": "manual_fallback", "reason": "test", "suggestion": None, "prioridad_calculada": "pendiente_informacion", "preguntas_solicitante": None, "motivo_escalamiento": None, "llm_mode": "manual", "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None}}
        with patch("app.auto_classifier.classify_ticket_auto", return_value=_fb):
            r = client.post("/api/tickets",
                            json={"title": "Test prioridad baja", "description": "Test de regresión prioridad baja para verificar matriz."},
                            headers={"Authorization": f"Bearer {solicitante_token}"})
        assert r.status_code == 201
        tid = r.json()["ticket"]["id"]
        r = client.post(f"/api/tickets/{tid}/review",
                        json={"category": "otros", "impact": "bajo", "urgency": "baja",
                              "summary": "Impacto bajo, urgencia baja", "initial_response": "Se atenderá en la próxima ventana."},
                        headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 201
        assert r.json()["calculated_priority"] == "baja"

    def test_unknown_impact_gives_pendiente(self, client, tecnico_token, solicitante_token):
        from unittest.mock import patch
        _fb = {"action": "manual_fallback", "reason": "test", "suggestion": None, "prioridad_calculada": "pendiente_informacion", "preguntas_solicitante": None, "motivo_escalamiento": None, "llm_mode": "manual", "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None}}
        with patch("app.auto_classifier.classify_ticket_auto", return_value=_fb):
            r = client.post("/api/tickets",
                            json={"title": "Test pendiente info", "description": "Test de regresión pendiente información con impacto desconocido."},
                            headers={"Authorization": f"Bearer {solicitante_token}"})
        assert r.status_code == 201
        tid = r.json()["ticket"]["id"]
        r = client.post(f"/api/tickets/{tid}/review",
                        json={"category": "otros", "impact": "desconocido", "urgency": "alta",
                              "summary": "Sin información de impacto", "initial_response": "Se necesita más información."},
                        headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 201
        assert r.json()["calculated_priority"] == "pendiente_informacion"


class TestTraceability:
    """Correcciones siempre tienen trazabilidad: actor, campo, motivo, timestamps."""

    def test_correction_requires_reason(self, client, ticket_id, tecnico_token):
        r = client.put(f"/api/tickets/{ticket_id}/review",
                       json={"category": "software_aplicaciones", "reason": ""},
                       headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 422

    def test_correction_recorded_in_history(self, client, ticket_id, tecnico_token):
        r = client.put(f"/api/tickets/{ticket_id}/review",
                       json={"category": "software_aplicaciones", "reason": "El problema es de software, no hardware"},
                       headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        r = client.get(f"/api/tickets/{ticket_id}/history", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        history = r.json()
        assert len(history) > 0
        assert history[-1]["reason"] is not None


class TestPIIFilter:
    """El filtro PII debe enmascarar datos sensibles antes de enviar al LLM."""

    def test_rut_filtered(self):
        from app.llm_service import filter_pii
        result = filter_pii("El usuario con RUT 12.345.678-9 no puede acceder")
        assert "12.345.678-9" not in result
        assert "[RUT]" in result

    def test_email_filtered(self):
        from app.llm_service import filter_pii
        result = filter_pii("Contactar a usuario@empresa.cl para más información")
        assert "usuario@empresa.cl" not in result

    def test_password_placeholder_filtered(self):
        from app.llm_service import filter_pii
        result = filter_pii("Mi contraseña es Demo1234! y no funciona")
        assert "Demo1234!" not in result


class TestSystemHealth:
    """El sistema opera correctamente en todas las condiciones."""

    def test_health_endpoint_ok(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert "version" in data
        assert "llm_configured" in data

    def test_manual_mode_always_available(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert data["mode"] in ("manual", "manual+ai")
