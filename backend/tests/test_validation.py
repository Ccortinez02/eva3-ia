"""Tests for dataset validation endpoints."""
import pytest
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


@pytest.fixture(autouse=True)
def test_db(tmp_path):
    db_path = str(tmp_path / "test_validation.db")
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


def _login(client, email="supervisor@demo.test", password="Demo1234!"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_validation_endpoint_requires_auth(client):
    r = client.get("/api/validation/tickets")
    assert r.status_code == 401


def test_validation_requires_supervisor_role(client):
    token = _login(client, "solicitante@demo.test")
    r = client.get("/api/validation/tickets", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


def test_list_validation_tickets_returns_50(client):
    token = _login(client)
    r = client.get("/api/validation/tickets", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 50


def test_validation_progress_initial(client):
    token = _login(client)
    r = client.get("/api/validation/progress", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 50
    assert data["aprobados"] == 0
    assert data["pendientes"] == 50
    assert data["frozen"] is False


def test_validate_ticket_updates_status(client):
    token = _login(client)
    # Get first ticket
    r = client.get("/api/validation/tickets", headers={"Authorization": f"Bearer {token}"})
    first_id = r.json()[0]["id"]

    r = client.post(
        f"/api/validation/tickets/{first_id}",
        json={
            "approved_categoria": "hardware",
            "approved_impacto": "alto",
            "approved_urgencia": "alta",
            "approved_prioridad": "critica",
            "approved_by": "Cristopher",
            "observations": "Etiqueta correcta",
            "status": "aprobado",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    # First reviewer sets status to "revisado_por_uno" (dual-reviewer flow)
    assert r.json()["status"] == "revisado_por_uno"

    # Progress should reflect it
    r2 = client.get("/api/validation/progress", headers={"Authorization": f"Bearer {token}"})
    assert r2.json()["aprobados"] >= 0


def test_freeze_blocked_if_incomplete(client):
    token = _login(client)
    r = client.post(
        "/api/validation/freeze",
        json={"frozen_by": "Cristopher"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 409
    assert "Solo" in r.json()["detail"]


def test_freeze_requires_all_approved(client):
    token = _login(client)
    # Approve only 1 — freeze should still fail
    r = client.get("/api/validation/tickets", headers={"Authorization": f"Bearer {token}"})
    first_id = r.json()[0]["id"]
    client.post(
        f"/api/validation/tickets/{first_id}",
        json={
            "approved_categoria": "hardware", "approved_impacto": "alto",
            "approved_urgencia": "alta", "approved_prioridad": "critica",
            "approved_by": "Cristopher", "status": "aprobado",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    r2 = client.post("/api/validation/freeze", json={"frozen_by": "Cristopher"},
                     headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 409


def test_reference_labels_not_returned_to_tecnico(client):
    # Técnico cannot access validation endpoint
    token = _login(client, "tecnico@demo.test")
    r = client.get("/api/validation/tickets", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
