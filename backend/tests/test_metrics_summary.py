"""Tests for metrics summary and evaluation stats."""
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
    db_path = str(tmp_path / "test_metrics_summary.db")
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
    return r.json()["access_token"]


def test_summary_empty_returns_no_data_state(client):
    token = _login(client)
    r = client.get("/api/evaluation/summary", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["scenario_a"]["status"] == "Sin mediciones"
    assert data["scenario_b"]["status"] == "Sin mediciones"
    assert data["scenario_a"]["mean_duration_s"] is None
    assert data["scenario_b"]["llm_mean_latency_ms"] is None


def test_summary_scenario_a_count_after_session(client):
    token = _login(client)
    tech_token = client.post("/api/auth/login",
                             json={"email": "tecnico@demo.test", "password": "Demo1234!"}).json()["access_token"]

    r = client.post("/api/evaluation/start/eval_001",
                    json={"evaluator_name": "Cristopher", "scenario": "A"},
                    headers={"Authorization": f"Bearer {tech_token}"})
    sid = r.json()["session_id"]
    client.post("/api/evaluation/finish/eval_001",
                json={"session_id": sid, "categoria_seleccionada": "hardware",
                      "impacto_seleccionado": "alto", "urgencia_seleccionada": "alta",
                      "resumen": "Test", "respuesta": "Test"},
                headers={"Authorization": f"Bearer {tech_token}"})

    r2 = client.get("/api/evaluation/summary", headers={"Authorization": f"Bearer {token}"})
    data = r2.json()
    assert data["scenario_a"]["count"] == 1
    assert data["scenario_a"]["status"] == "Con mediciones"
    assert data["scenario_a"]["mean_duration_s"] is not None


def test_validation_progress_initial(client):
    token = _login(client)
    r = client.get("/api/validation/progress", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 50
    assert data["frozen"] is False
    assert not data["ready_to_freeze"]


def test_accuracy_requires_validated_labels(client):
    # With no validated labels, accuracy must not be calculated
    token = _login(client)
    r = client.get("/api/evaluation/summary", headers={"Authorization": f"Bearer {token}"})
    data = r.json()
    # No accuracy fields since no labeled data
    assert "accuracy_categoria" not in data
    assert "macro_f1" not in data


def test_dataset_frozen_status_initial(client):
    token = _login(client)
    r = client.get("/api/validation/dataset-frozen", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["frozen"] is False
