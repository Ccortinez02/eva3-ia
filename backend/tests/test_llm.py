"""
Sprint 2 tests: LLM service, mock fallback, circuit breaker, PII filter,
priority-not-from-LLM, analysis persistence, manual fallback.
All use mock mode — no real API calls.
"""
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.database as app_db
from app.models import Base, AIAnalysis
from app.priority import calculate_priority
from app.llm_service import filter_pii, _parse_and_validate, MockLLMResponse, analyze_ticket, _circuit_breaker
from app.schemas import LLMSuggestionParsed
from pydantic import ValidationError


# --- Unit tests for PII filter ---

def test_filter_pii_rut():
    text = "El RUT del usuario es 12345678-9"
    result = filter_pii(text)
    assert "12345678-9" not in result
    assert "[RUT]" in result


def test_filter_pii_email():
    text = "Contactar a usuario@empresa.com"
    result = filter_pii(text)
    assert "usuario@empresa.com" not in result
    assert "[EMAIL]" in result


def test_filter_pii_ip():
    text = "El servidor tiene IP 192.168.1.100"
    result = filter_pii(text)
    assert "192.168.1.100" not in result
    assert "[IP]" in result


def test_filter_pii_preserves_description():
    text = "El sistema de RRHH no funciona"
    result = filter_pii(text)
    assert result == text  # no PII to filter


# --- Unit tests for JSON validation ---

def test_parse_valid_json():
    data = {
        "categoria": "Hardware",
        "impacto": "alto",
        "urgencia": "alta",
        "prioridad_sugerida": "critica",
        "resumen": "El monitor no enciende",
        "justificacion": "Sin monitor, el usuario no puede trabajar",
        "respuesta_sugerida": "Coordinaremos revisión técnica",
        "requiere_revision": True,
        "informacion_insuficiente": False,
        "datos_faltantes": "",
    }
    result = _parse_and_validate(json.dumps(data))
    assert result is not None
    assert result["requiere_revision"] is True  # always enforced


def test_parse_invalid_json_string():
    result = _parse_and_validate("esto no es json {{{")
    assert result is None


def test_parse_empty_string():
    result = _parse_and_validate("")
    assert result is None


def test_parse_json_with_extra_fields_forbidden():
    data = {
        "categoria": "Hardware",
        "impacto": "alto",
        "urgencia": "alta",
        "prioridad_sugerida": "critica",
        "resumen": "test",
        "justificacion": "test",
        "respuesta_sugerida": "test",
        "requiere_revision": True,
        "informacion_insuficiente": False,
        "datos_faltantes": "",
        "campo_extra_no_permitido": "valor",  # should cause rejection
    }
    result = _parse_and_validate(json.dumps(data))
    assert result is None  # extra fields forbidden


def test_parse_forces_requiere_revision_true():
    """requiere_revision MUST always be True regardless of LLM output."""
    data = {
        "categoria": "Hardware",
        "impacto": "alto",
        "urgencia": "alta",
        "prioridad_sugerida": "critica",
        "resumen": "test",
        "justificacion": "test",
        "respuesta_sugerida": "test",
        "requiere_revision": False,  # LLM says false
        "informacion_insuficiente": False,
        "datos_faltantes": "",
    }
    result = _parse_and_validate(json.dumps(data))
    assert result is not None
    assert result["requiere_revision"] is True  # MUST be forced to True


# --- Mock LLM tests ---

def test_analyze_ticket_no_api_key_returns_mock(monkeypatch):
    """When no API key configured, return mock mode."""
    monkeypatch.setattr("app.llm_service.settings.gemini_api_key", "")
    result = analyze_ticket("Título de prueba", "Descripción de prueba")
    assert result["mode"] == "mock"
    assert result["parsed"] is not None
    assert result["is_valid_json"] is True


def test_analyze_ticket_mock_has_requiere_revision(monkeypatch):
    monkeypatch.setattr("app.llm_service.settings.gemini_api_key", "")
    result = analyze_ticket("Test", "Test")
    assert result["parsed"]["requiere_revision"] is True


def test_analyze_ticket_force_mock():
    result = analyze_ticket("Título", "Descripción", force_mock=True)
    assert result["mode"] == "mock"
    assert result["model_id"] == "mock"


def test_circuit_breaker_open_returns_manual(monkeypatch):
    """When circuit breaker is open, return manual mode without attempting LLM."""
    monkeypatch.setattr("app.llm_service.settings.gemini_api_key", "fake-key-for-cb-test")
    # Force circuit open by recording failures
    _circuit_breaker._failures = 999
    _circuit_breaker._opened_at = __import__("time").monotonic()
    try:
        result = analyze_ticket("Test", "Test")
        assert result["mode"] == "manual"
        assert "circuit_breaker" in result["error_message"]
    finally:
        _circuit_breaker._failures = 0
        _circuit_breaker._opened_at = None


def test_priority_not_from_llm():
    """
    Priority must ALWAYS be calculated by backend matrix.
    LLM prioridad_sugerida is advisory only and never used for actual ticket priority.
    """
    # Simulate LLM suggesting wrong priority
    llm_data = {
        "categoria": "Hardware",
        "impacto": "bajo",
        "urgencia": "baja",
        "prioridad_sugerida": "critica",  # LLM says critica, but matrix says baja
        "resumen": "test",
        "justificacion": "test",
        "respuesta_sugerida": "test",
        "requiere_revision": True,
        "informacion_insuficiente": False,
        "datos_faltantes": "",
    }
    # Backend matrix must override LLM suggestion
    actual_priority = calculate_priority("bajo", "baja")
    assert actual_priority == "baja"
    assert llm_data["prioridad_sugerida"] == "critica"
    # They are different — LLM is never the authority
    assert actual_priority != llm_data["prioridad_sugerida"]


def test_no_pii_in_filtered_prompt():
    """PII in title/description must be filtered before sending."""
    titulo = "El usuario juan@empresa.com tiene problema con RUT 12345678-9"
    descripcion = "IP 10.0.0.1 del servidor falla"
    titulo_filtered = filter_pii(titulo)
    desc_filtered = filter_pii(descripcion)
    assert "juan@empresa.com" not in titulo_filtered
    assert "12345678-9" not in titulo_filtered
    assert "10.0.0.1" not in desc_filtered
    assert "[EMAIL]" in titulo_filtered
    assert "[RUT]" in titulo_filtered
    assert "[IP]" in desc_filtered


# --- Integration tests (no real API calls) ---

@pytest.fixture(scope="function")
def client_s2(tmp_path, monkeypatch):
    """Test client with fresh in-memory DB for Sprint 2 tests."""
    db_url = f"sqlite:///{tmp_path}/test_s2.db"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(app_db, "engine", engine)
    monkeypatch.setattr(app_db, "SessionLocal", TestingSessionLocal)
    Base.metadata.create_all(bind=engine)

    from main import app
    from app.seeds import seed_demo_users
    db = TestingSessionLocal()
    seed_demo_users(db)
    db.close()

    with TestClient(app) as c:
        yield c, TestingSessionLocal


def _login(client, email="tecnico@demo.test", password="Demo1234!"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_analysis_saved_in_db(client_s2, monkeypatch):
    """Analysis result must persist in ai_analyses table."""
    monkeypatch.setattr("app.llm_service.settings.gemini_api_key", "")
    client, SessionLocal = client_s2
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Create ticket
    r = client.post("/api/tickets", json={"title": "Test analysis", "description": "Test description for analysis"}, headers=headers)
    assert r.status_code == 201
    ticket_id = r.json()["ticket"]["id"]

    # Request analysis
    r = client.post(f"/api/tickets/{ticket_id}/analyze", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["mode"] in ("mock", "ai", "manual")
    assert data["requires_human_review"] is True

    # Verify persisted in DB
    db = SessionLocal()
    try:
        saved = db.query(AIAnalysis).filter(AIAnalysis.ticket_id == ticket_id).first()
        assert saved is not None
        assert saved.ticket_id == ticket_id
    finally:
        db.close()


def test_manual_fallback_works_without_llm(client_s2):
    """Manual classification must work regardless of LLM status."""
    client, _ = client_s2
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Create and classify manually — no LLM call needed
    r = client.post("/api/tickets", json={"title": "Falla VPN", "description": "No puedo conectarme a la VPN corporativa desde casa."}, headers=headers)
    assert r.status_code == 201
    ticket_id = r.json()["ticket"]["id"]

    r = client.post(f"/api/tickets/{ticket_id}/review", json={
        "category": "conectividad_redes",
        "impact": "medio",
        "urgency": "alta",
        "summary": "Sin acceso a VPN",
        "initial_response": "Revisaremos el problema con VPN.",
    }, headers=headers)
    assert r.status_code == 201
    data = r.json()
    # Priority calculated by backend, not from LLM
    assert data["calculated_priority"] == "alta"


def test_analyze_requires_tecnico_role(client_s2):
    """Solicitante cannot call analyze endpoint."""
    client, _ = client_s2
    token = _login(client, "solicitante@demo.test", "Demo1234!")
    headers = {"Authorization": f"Bearer {token}"}

    # Create ticket as solicitante
    r = client.post("/api/tickets", json={"title": "Mi ticket", "description": "Descripción de mi problema."}, headers=headers)
    assert r.status_code == 201
    ticket_id = r.json()["ticket"]["id"]

    # Try to analyze as solicitante — should be forbidden
    r = client.post(f"/api/tickets/{ticket_id}/analyze", headers=headers)
    assert r.status_code == 403


def test_get_analysis_requires_auth(client_s2):
    """Must be authenticated to get analysis."""
    client, _ = client_s2
    r = client.get("/api/tickets/nonexistent-id/analysis")
    assert r.status_code == 401
