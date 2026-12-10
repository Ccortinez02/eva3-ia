"""Tests for evaluation session endpoints (Scenarios A and B)."""
import pytest
import time
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

import app.database as app_db
from app.models import Base
from main import app
from app.seeds import seed_demo_users

TICKET_REF = "eval_001"


@pytest.fixture(autouse=True)
def test_db(tmp_path):
    db_path = str(tmp_path / "test_eval.db")
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    app_db.engine = engine
    app_db.SessionLocal = TestingSessionLocal
    db = TestingSessionLocal()
    seed_demo_users(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


def _login(client, email="tecnico@demo.test", password="Demo1234!"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_start_manual_session(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/{TICKET_REF}",
        json={"evaluator_name": "Cristopher", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["session_id"]
    assert data["is_valid"] is False
    assert data["is_aborted"] is False
    assert data["scenario"] == "A"


def test_finish_manual_session_records_duration(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/{TICKET_REF}",
        json={"evaluator_name": "Cristopher", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = r.json()["session_id"]

    r2 = client.post(
        f"/api/evaluation/finish/{TICKET_REF}",
        json={
            "session_id": session_id,
            "categoria_seleccionada": "hardware",
            "impacto_seleccionado": "alto",
            "urgencia_seleccionada": "alta",
            "resumen": "Fallo de hardware crítico",
            "respuesta": "Se escala a soporte de hardware",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 200
    data = r2.json()
    assert data["is_valid"] is True
    assert data["duration_seconds"] is not None
    assert data["duration_seconds"] >= 0
    assert data["prioridad_calculada"] == "critica"  # alto + alta → critica


def test_duration_non_negative(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/eval_002",
        json={"evaluator_name": "Benjamin", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = r.json()["session_id"]
    r2 = client.post(
        f"/api/evaluation/finish/eval_002",
        json={
            "session_id": session_id,
            "categoria_seleccionada": "conectividad_redes",
            "impacto_seleccionado": "medio",
            "urgencia_seleccionada": "baja",
            "resumen": "Corte de red",
            "respuesta": "Revisar switch",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.json()["duration_seconds"] >= 0


def test_abort_session(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/eval_003",
        json={"evaluator_name": "Cristopher", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = r.json()["session_id"]
    r2 = client.post(
        f"/api/evaluation/abort/eval_003",
        json={"session_id": session_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 200
    assert r2.json()["is_aborted"] is True


def test_finish_aborted_session_fails(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/eval_004",
        json={"evaluator_name": "Cristopher", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = r.json()["session_id"]
    client.post(f"/api/evaluation/abort/eval_004", json={"session_id": session_id},
                headers={"Authorization": f"Bearer {token}"})
    r2 = client.post(
        f"/api/evaluation/finish/eval_004",
        json={
            "session_id": session_id,
            "categoria_seleccionada": "hardware",
            "impacto_seleccionado": "bajo",
            "urgencia_seleccionada": "baja",
            "resumen": "test", "respuesta": "test",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 409


def test_scenario_b_records_llm_metrics(client):
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/eval_005",
        json={"evaluator_name": "Benjamin", "scenario": "B"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = r.json()["session_id"]
    r2 = client.post(
        f"/api/evaluation/finish/eval_005",
        json={
            "session_id": session_id,
            "categoria_seleccionada": "correo_electronico",
            "impacto_seleccionado": "medio",
            "urgencia_seleccionada": "media",
            "resumen": "Problema de correo",
            "respuesta": "Revisar configuración SMTP",
            "llm_latency_ms": 2300.5,
            "llm_tokens_in": 519.0,
            "llm_tokens_out": 224.0,
            "llm_cost_clp": 0.47,
            "llm_categoria_sugerida": "correo_electronico",
            "llm_impacto_sugerido": "medio",
            "llm_urgencia_sugerida": "media",
            "correcciones_realizadas": [],
            "utilidad_respuesta": 4,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 200
    data = r2.json()
    assert data["is_valid"] is True
    assert data["prioridad_calculada"] == "media"  # medio + media → media


def test_reference_labels_hidden_from_evaluator_endpoint(client):
    # The evaluation endpoints return session data, NOT reference labels
    token = _login(client)
    r = client.post(
        f"/api/evaluation/start/{TICKET_REF}",
        json={"evaluator_name": "Cristopher", "scenario": "A"},
        headers={"Authorization": f"Bearer {token}"},
    )
    data = r.json()
    # Reference label fields should NOT be present
    assert "etiqueta_categoria" not in data
    assert "etiqueta_prioridad" not in data
    assert "original_categoria" not in data


def test_evaluation_requires_auth(client):
    r = client.post(f"/api/evaluation/start/{TICKET_REF}",
                    json={"evaluator_name": "X", "scenario": "A"})
    assert r.status_code == 401


def test_sessions_list_requires_supervisor(client):
    token = _login(client, "solicitante@demo.test")
    r = client.get("/api/evaluation/sessions", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
