import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.models import User
from app.auth import hash_password
import app.database as app_db

# Default mock for auto_classifier — prevents real LLM calls during tests
_DEFAULT_CLASSIFIER_MOCK = {
    "action": "manual_fallback",
    "reason": "LLM no disponible (entorno de prueba)",
    "suggestion": None,
    "prioridad_calculada": "pendiente_informacion",
    "preguntas_solicitante": None,
    "motivo_escalamiento": None,
    "llm_mode": "manual",
    "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None},
}


@pytest.fixture(autouse=True)
def mock_auto_classifier_default(request):
    """Auto-mock classify_ticket_auto in route-level tests to prevent real LLM calls.
    Skipped for tests marked with 'no_classifier_autouse' or in test_auto_classifier.py.
    """
    if "no_classifier_autouse" in request.keywords:
        yield
        return
    # Skip for test_auto_classifier unit tests (they patch directly)
    if hasattr(request, "fspath") and "test_auto_classifier" in str(request.fspath):
        yield
        return
    with patch("app.auto_classifier.classify_ticket_auto", return_value=_DEFAULT_CLASSIFIER_MOCK):
        yield

TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    # StaticPool ensures all connections share the same in-memory DB
    eng = create_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(eng, "connect")
    def set_fk(conn, _):
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=eng)
    yield eng
    Base.metadata.drop_all(bind=eng)
    eng.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    Session = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture(scope="function")
def client(db_session, db_engine):
    # Redirect app engine so lifespan uses the test DB
    original_engine = app_db.engine
    original_session_local = app_db.SessionLocal
    app_db.engine = db_engine
    app_db.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    from main import app
    from app.database import get_db
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    app_db.engine = original_engine
    app_db.SessionLocal = original_session_local


@pytest.fixture(scope="function")
def demo_users(db_session):
    users = {
        "solicitante": User(
            email="sol@test.test",
            full_name="Solicitante Test",
            role="solicitante",
            hashed_password=hash_password("Pass1234!"),
        ),
        "solicitante2": User(
            email="sol2@test.test",
            full_name="Solicitante 2",
            role="solicitante",
            hashed_password=hash_password("Pass1234!"),
        ),
        "tecnico": User(
            email="tec@test.test",
            full_name="Técnico Test",
            role="tecnico",
            hashed_password=hash_password("Pass1234!"),
        ),
        "supervisor": User(
            email="sup@test.test",
            full_name="Supervisor Test",
            role="supervisor",
            hashed_password=hash_password("Pass1234!"),
        ),
        "admin": User(
            email="adm@test.test",
            full_name="Admin Test",
            role="administrador",
            hashed_password=hash_password("Pass1234!"),
        ),
    }
    for u in users.values():
        db_session.add(u)
    db_session.commit()
    return users


def auth_headers(client, email, password="Pass1234!"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"Login failed for {email}: {r.text}"
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
