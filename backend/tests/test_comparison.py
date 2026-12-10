"""
Tests Sprint 4 — comparación A/B y endpoints de resultados.
"""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


# --- Unit tests for _build_comparison ---

from app.routes.results_routes import _build_comparison


class TestBuildComparison:
    def _sample_a(self):
        return {
            "scenario": "A",
            "total_tickets": 50,
            "clasificados": 50,
            "abstenciones": 0,
            "fallos": 0,
            "categoria": {"accuracy": 0.80, "macro_f1": 0.78},
            "prioridad": {"accuracy": 0.75},
            "latency_ms": {"mean": 120000.0},
            "etiquetas_validadas": False,
            "timestamp_utc": "2026-12-09T10:00:00Z",
        }

    def _sample_b(self):
        return {
            "scenario": "B",
            "total_tickets": 50,
            "clasificados": 47,
            "abstenciones": 3,
            "fallos": 0,
            "categoria": {"accuracy": 0.88, "macro_f1": 0.86},
            "prioridad": {"accuracy": 0.82},
            "latency_ms": {"mean": 3500.0},
            "mock_mode": True,
            "llm_configured": False,
            "etiquetas_validadas": False,
            "timestamp_utc": "2026-12-09T10:30:00Z",
        }

    def test_comparison_has_required_keys(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        for key in ["scenario_a", "scenario_b", "comparison_rows", "derived", "meta_targets", "caveat"]:
            assert key in result, f"Falta clave: {key}"

    def test_delta_calculated(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        rows = {r["metric"]: r for r in result["comparison_rows"]}
        # Accuracy categoría B > A → delta positivo
        delta = rows["Accuracy Categoría"]["delta"]
        assert delta == pytest.approx(0.88 - 0.80, abs=1e-4)

    def test_time_reduction_calculated(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        tr = result["derived"]["time_reduction"]
        # (120000 - 3500) / 120000 ≈ 0.9708
        assert tr == pytest.approx((120000 - 3500) / 120000, abs=1e-3)

    def test_scenario_b_abstenciones_recorded(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        assert result["scenario_b"]["abstenciones"] == 3

    def test_caveat_present(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        assert "orientativas" in result["caveat"]

    def test_meta_targets_present(self):
        result = _build_comparison(self._sample_a(), self._sample_b(), "a.json", "b.json")
        mt = result["meta_targets"]
        assert mt["categoria_accuracy"] == 0.90
        assert mt["prioridad_accuracy"] == 0.85


# --- Integration tests for /api/results endpoints ---

@pytest.fixture(scope="module")
def api_client():
    from fastapi.testclient import TestClient
    import sys
    sys.path.insert(0, str(Path(__file__).parents[1]))
    from main import app
    return TestClient(app)


@pytest.fixture(scope="module")
def tecnico_token(api_client):
    r = api_client.post("/api/auth/login", json={"email": "tecnico@demo.test", "password": "Demo1234!"})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def solicitante_token(api_client):
    r = api_client.post("/api/auth/login", json={"email": "solicitante@demo.test", "password": "Demo1234!"})
    assert r.status_code == 200
    return r.json()["access_token"]


class TestResultsEndpoints:
    def test_list_results_requires_auth(self, api_client):
        r = api_client.get("/api/results")
        assert r.status_code == 401

    def test_list_results_returns_structure(self, api_client, tecnico_token):
        r = api_client.get("/api/results", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 200
        data = r.json()
        assert "results" in data
        assert "count" in data

    def test_solicitante_cannot_access_results(self, api_client, solicitante_token):
        r = api_client.get("/api/results", headers={"Authorization": f"Bearer {solicitante_token}"})
        assert r.status_code == 403

    def test_compare_returns_404_when_no_results(self, api_client, tecnico_token):
        """Si no hay archivos de escenarios, debe retornar 404."""
        with patch("app.routes.results_routes._list_scenario_files", return_value=[]):
            r = api_client.get("/api/results/compare", headers={"Authorization": f"Bearer {tecnico_token}"})
        assert r.status_code == 404

    def test_path_traversal_blocked(self, api_client, tecnico_token):
        r = api_client.get(
            "/api/results/../../../etc/passwd",
            headers={"Authorization": f"Bearer {tecnico_token}"},
        )
        assert r.status_code in (400, 404, 422)

    def test_compare_with_mock_files(self, api_client, tecnico_token, tmp_path):
        """Crea archivos temporales y prueba el endpoint de comparación."""
        sample_a = {
            "scenario": "A",
            "total_tickets": 10,
            "clasificados": 10,
            "abstenciones": 0,
            "fallos": 0,
            "categoria": {"accuracy": 0.80, "macro_f1": 0.78},
            "prioridad": {"accuracy": 0.75},
            "latency_ms": {"mean": 100000.0},
            "etiquetas_validadas": False,
            "timestamp_utc": "2026-12-09T10:00:00Z",
        }
        sample_b = {
            "scenario": "B",
            "total_tickets": 10,
            "clasificados": 10,
            "abstenciones": 0,
            "fallos": 0,
            "categoria": {"accuracy": 0.90, "macro_f1": 0.88},
            "prioridad": {"accuracy": 0.85},
            "latency_ms": {"mean": 2000.0},
            "mock_mode": True,
            "llm_configured": False,
            "etiquetas_validadas": False,
            "timestamp_utc": "2026-12-09T11:00:00Z",
        }
        file_a = tmp_path / "scenario_A_test.json"
        file_b = tmp_path / "scenario_B_test.json"
        file_a.write_text(json.dumps(sample_a))
        file_b.write_text(json.dumps(sample_b))

        with patch("app.routes.results_routes._get_results_dir", return_value=tmp_path):
            r = api_client.get(
                f"/api/results/compare?file_a={file_a.name}&file_b={file_b.name}",
                headers={"Authorization": f"Bearer {tecnico_token}"},
            )
        assert r.status_code == 200
        data = r.json()
        assert data["scenario_a"]["categoria_accuracy"] == 0.80
        assert data["scenario_b"]["categoria_accuracy"] == 0.90
