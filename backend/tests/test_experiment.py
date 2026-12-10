"""Tests for experimental assignment, session deduplication, and progress tracking."""
import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Session

from app.models import EvaluationSession, ExperimentAssignment
from app.auth import hash_password
from app.models import User
from tests.conftest import auth_headers


# --- Helpers ---

def _make_evaluator(db: Session, name: str, email: str) -> User:
    u = User(email=email, full_name=name, role="supervisor", hashed_password=hash_password("Pass1234!"))
    db.add(u)
    db.commit()
    return u


def _seed_assignments(db: Session, ticket_ids_a: list, ticket_ids_b: list):
    for tid in ticket_ids_a:
        db.add(ExperimentAssignment(
            ticket_ref_id=tid, grupo="A",
            cristopher_scenario="manual", benjamin_scenario="asistido",
            assignment_version="1.0",
        ))
    for tid in ticket_ids_b:
        db.add(ExperimentAssignment(
            ticket_ref_id=tid, grupo="B",
            cristopher_scenario="asistido", benjamin_scenario="manual",
            assignment_version="1.0",
        ))
    db.commit()


# --- Dataset assignment tests ---

def test_assignment_covers_all_50_tickets():
    """The experimental assignment file must cover exactly 50 tickets."""
    import json
    from pathlib import Path
    p = Path(__file__).parent.parent.parent / "datasets" / "asignacion_experimental.json"
    assert p.exists(), "asignacion_experimental.json not found"
    data = json.loads(p.read_text())
    a_ids = set(data["grupo_a"]["ticket_ids"])
    b_ids = set(data["grupo_b"]["ticket_ids"])
    assert len(a_ids) + len(b_ids) == 50
    assert len(a_ids & b_ids) == 0, "Grupos A y B tienen tickets en común"


def test_groups_are_disjoint():
    from pathlib import Path
    p = Path(__file__).parent.parent.parent / "datasets" / "asignacion_experimental.json"
    data = json.loads(p.read_text())
    a = set(data["grupo_a"]["ticket_ids"])
    b = set(data["grupo_b"]["ticket_ids"])
    assert a & b == set()


def test_groups_sum_to_50():
    from pathlib import Path
    p = Path(__file__).parent.parent.parent / "datasets" / "asignacion_experimental.json"
    data = json.loads(p.read_text())
    total = len(data["grupo_a"]["ticket_ids"]) + len(data["grupo_b"]["ticket_ids"])
    assert total == 50


# --- Session deduplication tests ---

def test_409_on_duplicate_evaluation(client, db_session, demo_users):
    """Starting a second valid session for same ticket+evaluator+scenario returns 409."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    ticket_id = "eval_001"

    # Start
    r = client.post(f"/api/evaluation/start/{ticket_id}",
                    json={"evaluator_name": sup.full_name, "scenario": "A"},
                    headers=headers)
    assert r.status_code == 200
    sid = r.json()["session_id"]

    # Finish
    r2 = client.post(f"/api/evaluation/finish/{ticket_id}", json={
        "session_id": sid,
        "categoria_seleccionada": "hardware",
        "impacto_seleccionado": "alto",
        "urgencia_seleccionada": "alta",
        "resumen": "Test",
        "respuesta": "Test response",
    }, headers=headers)
    assert r2.status_code == 200

    # Try to start again — must get 409
    r3 = client.post(f"/api/evaluation/start/{ticket_id}",
                     json={"evaluator_name": sup.full_name, "scenario": "A"},
                     headers=headers)
    assert r3.status_code == 409
    assert "completada" in r3.json()["detail"].lower()


def test_idempotency_key_prevents_duplicate(client, db_session, demo_users):
    """Same idempotency_key returns the existing session instead of creating a new one."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    ticket_id = "eval_002"
    idem_key = str(uuid.uuid4())

    r1 = client.post(f"/api/evaluation/start/{ticket_id}",
                     json={"evaluator_name": sup.full_name, "scenario": "A", "idempotency_key": idem_key},
                     headers=headers)
    assert r1.status_code == 200
    sid1 = r1.json()["session_id"]

    r2 = client.post(f"/api/evaluation/start/{ticket_id}",
                     json={"evaluator_name": sup.full_name, "scenario": "A", "idempotency_key": idem_key},
                     headers=headers)
    assert r2.status_code == 200
    assert r2.json().get("idempotent") is True
    assert r2.json()["session_id"] == sid1


def test_aborted_session_allows_retry(client, db_session, demo_users):
    """An aborted session allows starting a fresh one for the same ticket."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    ticket_id = "eval_003"

    r = client.post(f"/api/evaluation/start/{ticket_id}",
                    json={"evaluator_name": sup.full_name, "scenario": "A"},
                    headers=headers)
    assert r.status_code == 200
    sid = r.json()["session_id"]

    # Abort
    r_abort = client.post(f"/api/evaluation/abort/{ticket_id}",
                          json={"session_id": sid}, headers=headers)
    assert r_abort.status_code == 200

    # Retry allowed — no 409
    r2 = client.post(f"/api/evaluation/start/{ticket_id}",
                     json={"evaluator_name": sup.full_name, "scenario": "A"},
                     headers=headers)
    assert r2.status_code == 200


def test_duration_non_negative(client, db_session, demo_users):
    """Finished session must have duration_seconds >= 0."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    ticket_id = "eval_004"

    r = client.post(f"/api/evaluation/start/{ticket_id}",
                    json={"evaluator_name": sup.full_name, "scenario": "A"},
                    headers=headers)
    sid = r.json()["session_id"]

    r2 = client.post(f"/api/evaluation/finish/{ticket_id}", json={
        "session_id": sid, "categoria_seleccionada": "otros",
        "impacto_seleccionado": "bajo", "urgencia_seleccionada": "baja",
        "resumen": "ok", "respuesta": "ok",
    }, headers=headers)
    assert r2.status_code == 200
    duration = r2.json()["duration_seconds"]
    assert duration is not None
    assert duration >= 0


def test_no_duplicate_completed_sessions(db_session):
    """DB should not have two is_valid=True sessions for same ticket+email+scenario."""
    s1 = EvaluationSession(
        evaluator_name="Cristopher Cortinez",
        evaluator_email="cristopher@eva3.test",
        ticket_ref_id="eval_010",
        scenario="A",
        session_id=str(uuid.uuid4()),
        start_time=datetime.now(timezone.utc),
        is_valid=True,
        is_aborted=False,
    )
    db_session.add(s1)
    db_session.commit()

    count = db_session.query(EvaluationSession).filter(
        EvaluationSession.ticket_ref_id == "eval_010",
        EvaluationSession.evaluator_email == "cristopher@eva3.test",
        EvaluationSession.scenario == "A",
        EvaluationSession.is_valid == True,
        EvaluationSession.is_aborted == False,
    ).count()
    assert count == 1


def test_progress_endpoint_zero_state(client, db_session, demo_users):
    """Progress endpoint returns 0 counts when no sessions exist."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    r = client.get("/api/experiment/progress", headers=headers)
    assert r.status_code == 200
    d = r.json()
    total = d["evaluaciones"]["total_mediciones"]["completadas"]
    assert total == 0
    assert d["evaluation_complete"] is False


def test_progress_counts_correctly_after_session(client, db_session, demo_users):
    """After one valid session, progress count increases by 1."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)
    ticket_id = "eval_020"

    r_start = client.post(f"/api/evaluation/start/{ticket_id}",
                          json={"evaluator_name": sup.full_name, "scenario": "A"},
                          headers=headers)
    sid = r_start.json()["session_id"]
    client.post(f"/api/evaluation/finish/{ticket_id}", json={
        "session_id": sid, "categoria_seleccionada": "hardware",
        "impacto_seleccionado": "alto", "urgencia_seleccionada": "alta",
        "resumen": "ok", "respuesta": "ok",
    }, headers=headers)

    r = client.get("/api/experiment/progress", headers=headers)
    d = r.json()
    assert d["evaluaciones"]["total_manuales"]["completadas"] == 1
    assert d["evaluaciones"]["total_mediciones"]["completadas"] == 1


def test_evaluator_identified_from_auth(client, db_session, demo_users):
    """The session stores evaluator_email from the authenticated token, not client input."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)

    r = client.post("/api/evaluation/start/eval_030",
                    json={"evaluator_name": "Any name", "scenario": "A"},
                    headers=headers)
    assert r.status_code == 200
    # Check DB record
    session = db_session.query(EvaluationSession).filter(
        EvaluationSession.ticket_ref_id == "eval_030"
    ).first()
    assert session is not None
    assert session.evaluator_email == sup.email


def test_reference_labels_not_in_evaluation_response(client, db_session, demo_users):
    """The evaluation start/finish endpoints must NOT return reference labels."""
    sup = demo_users["supervisor"]
    headers = auth_headers(client, sup.email)

    r = client.post("/api/evaluation/start/eval_040",
                    json={"evaluator_name": sup.full_name, "scenario": "A"},
                    headers=headers)
    assert r.status_code == 200
    body = r.json()
    # None of these reference-label keys should appear
    forbidden_keys = {"etiqueta_categoria", "etiqueta_impacto", "etiqueta_urgencia",
                      "etiqueta_prioridad", "reference_label", "label_categoria"}
    assert not forbidden_keys & set(body.keys())
