import pytest
from .conftest import auth_headers


def test_metrics_empty_db(client, demo_users):
    headers = auth_headers(client, "sup@test.test")
    r = client.get("/api/metrics", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total_tickets"] == 0
    assert data["timing_stats"]["count"] == 0
    assert data["timing_stats"]["mean"] is None
    assert "Sin mediciones" in data["timing_stats"]["sample_size_note"]


def test_metrics_with_tickets(client, demo_users):
    headers_sol = auth_headers(client, "sol@test.test")
    headers_tec = auth_headers(client, "tec@test.test")
    headers_sup = auth_headers(client, "sup@test.test")

    # Create two tickets
    for i in range(2):
        r = client.post("/api/tickets", json={"title": f"Ticket {i}", "description": "desc"}, headers=headers_sol)
        ticket_id = r.json()["ticket"]["id"]
        review = {
            "category": "hardware",
            "impact": "alto",
            "urgency": "alta",
            "summary": "Resumen",
            "initial_response": "Respuesta",
        }
        client.post(f"/api/tickets/{ticket_id}/review", json=review, headers=headers_tec)

    r = client.get("/api/metrics", headers=headers_sup)
    assert r.status_code == 200
    data = r.json()
    assert data["total_tickets"] == 2
    assert data["by_status"].get("clasificado", 0) == 2
    assert data["by_category"].get("hardware", 0) == 2
    assert data["by_priority"].get("critica", 0) == 2


def test_metrics_sample_size_note_present(client, demo_users):
    headers = auth_headers(client, "sup@test.test")
    r = client.get("/api/metrics", headers=headers)
    assert r.status_code == 200
    assert r.json()["timing_stats"]["sample_size_note"] != ""


def test_metrics_timing_unit_seconds(client, demo_users):
    headers = auth_headers(client, "sup@test.test")
    r = client.get("/api/metrics", headers=headers)
    assert r.json()["timing_stats"]["unit"] == "seconds"
