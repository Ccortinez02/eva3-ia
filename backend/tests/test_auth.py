import pytest
from .conftest import auth_headers


def test_login_success(client, demo_users):
    r = client.post("/api/auth/login", json={"email": "sol@test.test", "password": "Pass1234!"})
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["user"]["email"] == "sol@test.test"
    assert data["user"]["role"] == "solicitante"


def test_login_wrong_password(client, demo_users):
    r = client.post("/api/auth/login", json={"email": "sol@test.test", "password": "wrongpass"})
    assert r.status_code == 401


def test_login_nonexistent_user(client, demo_users):
    r = client.post("/api/auth/login", json={"email": "nobody@test.test", "password": "Pass1234!"})
    assert r.status_code == 401


def test_me_authenticated(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "sol@test.test"


def test_me_no_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_me_invalid_token(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer invalidtoken"})
    assert r.status_code == 401


def test_create_ticket_no_auth(client):
    r = client.post("/api/tickets", json={"title": "t", "description": "d"})
    assert r.status_code == 401


def test_metrics_forbidden_for_solicitante(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = client.get("/api/metrics", headers=headers)
    assert r.status_code == 403


def test_metrics_allowed_for_supervisor(client, demo_users):
    headers = auth_headers(client, "sup@test.test")
    r = client.get("/api/metrics", headers=headers)
    assert r.status_code == 200


def test_history_requires_auth(client):
    r = client.get("/api/tickets/some-id/history")
    assert r.status_code == 401


def test_logout_returns_message(client, demo_users):
    headers = auth_headers(client, "sol@test.test")
    r = client.post("/api/auth/logout", headers=headers)
    assert r.status_code == 200
    assert "message" in r.json()
