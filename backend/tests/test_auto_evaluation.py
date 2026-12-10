"""Tests for the automated evaluation runner."""
import json
import pytest
from pathlib import Path
from unittest.mock import patch


_MOCK_ANALYZE_RESULT = {
    "mode": "mock",
    "reason": "dry run",
    "parsed": {
        "categoria": "Hardware",
        "impacto": "medio",
        "urgencia": "media",
        "prioridad_sugerida": "media",
        "resumen": "test",
        "justificacion": "test",
        "respuesta_sugerida": "test",
        "requiere_revision": True,
        "informacion_insuficiente": False,
        "datos_faltantes": "",
        "confianza": "alta",
    },
    "raw_response": "{}",
    "model_id": "mock",
    "prompt_version": "v1",
    "latency_ms": 10.0,
    "tokens_input": None,
    "tokens_output": None,
    "cost_clp_estimate": None,
    "is_valid_json": True,
    "error_message": None,
    "attempts": 1,
}


def test_auto_eval_dry_run_completes(tmp_path):
    """Dry run should complete without errors and save result files."""
    from evaluation.auto_eval import run_auto_evaluation
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        summary = run_auto_evaluation(tmp_path, dry_run=True)
    assert summary["total_tickets"] == 50
    assert summary["dry_run"] is True
    # Result files should be saved
    result_files = list(tmp_path.glob("eval_results_*.json"))
    summary_files = list(tmp_path.glob("eval_summary_*.json"))
    assert len(result_files) == 1
    assert len(summary_files) == 1


def test_auto_eval_accuracy_format(tmp_path):
    """Accuracy fields should have value, numerator, denominator."""
    from evaluation.auto_eval import run_auto_evaluation
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        summary = run_auto_evaluation(tmp_path, dry_run=True)
    for field in ("accuracy_categoria", "accuracy_impacto", "accuracy_urgencia", "accuracy_prioridad"):
        acc = summary[field]
        assert "value" in acc
        assert "numerator" in acc
        assert "denominator" in acc
        assert acc["denominator"] > 0  # at least some evaluable tickets


def test_auto_eval_no_label_modification(tmp_path):
    """Dataset file must NOT be modified by evaluation."""
    from evaluation.auto_eval import run_auto_evaluation, DATASET_PATH
    original_mtime = DATASET_PATH.stat().st_mtime
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        run_auto_evaluation(tmp_path, dry_run=True)
    assert DATASET_PATH.stat().st_mtime == original_mtime


def test_auto_eval_excludes_info_insuficiente(tmp_path):
    """INFORMACION_INSUFICIENTE tickets should be excluded from accuracy calculation."""
    from evaluation.auto_eval import run_auto_evaluation
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        summary = run_auto_evaluation(tmp_path, dry_run=True)
    total = summary["total_tickets"]
    evaluables = summary["evaluables"]
    excluidos = summary["info_insuficiente_excluidos"]
    assert total == 50
    assert excluidos >= 0
    assert evaluables + excluidos == total
    # Accuracy denominator matches evaluables
    assert summary["accuracy_categoria"]["denominator"] == evaluables


def test_auto_eval_saves_results(tmp_path):
    """Results file should contain 50 entries with required fields."""
    from evaluation.auto_eval import run_auto_evaluation
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        run_auto_evaluation(tmp_path, dry_run=True)
    result_file = sorted(tmp_path.glob("eval_results_*.json"))[0]
    data = json.loads(result_file.read_text(encoding="utf-8"))
    results = data["results"]
    assert len(results) == 50
    for r in results:
        assert "ticket_id" in r
        assert "referencia" in r
        assert "prediccion" in r
        assert "aciertos" in r
        assert "llm_mode" in r


def test_auto_eval_free_tier_note_present(tmp_path):
    """Summary must include the free tier and AI-label notes."""
    from evaluation.auto_eval import run_auto_evaluation
    with patch("app.llm_service.analyze_ticket", return_value=_MOCK_ANALYZE_RESULT):
        summary = run_auto_evaluation(tmp_path, dry_run=True)
    assert "nota_etiquetas" in summary
    assert "NO validadas" in summary["nota_etiquetas"]
    assert "nota_free_tier" in summary
    assert "Free Tier" in summary["nota_free_tier"]
