"""
Tests Sprint 3 — evaluación y métricas.
"""

import pytest
from evaluation.metrics import (
    accuracy,
    macro_f1,
    confusion_matrix,
    latency_stats,
    build_evaluation_report,
)


class TestAccuracy:
    def test_perfect(self):
        preds = ["hardware", "correo_electronico", "redes"]
        refs = ["hardware", "correo_electronico", "redes"]
        result = accuracy(preds, refs)
        assert result["value"] == 1.0
        assert result["denominator"] == 3

    def test_partial(self):
        preds = ["hardware", "otros", "redes"]
        refs = ["hardware", "correo_electronico", "redes"]
        result = accuracy(preds, refs)
        assert result["value"] == pytest.approx(2 / 3, abs=1e-3)

    def test_empty_returns_none(self):
        result = accuracy([], [])
        assert result["value"] is None
        assert result["denominator"] == 0

    def test_length_mismatch_raises(self):
        with pytest.raises(ValueError):
            accuracy(["a"], ["a", "b"])


class TestMacroF1:
    def test_perfect_binary(self):
        preds = ["a", "b", "a", "b"]
        refs = ["a", "b", "a", "b"]
        result = macro_f1(preds, refs)
        assert result["macro_f1"] == 1.0

    def test_all_wrong_gives_zero(self):
        preds = ["a", "a"]
        refs = ["b", "b"]
        result = macro_f1(preds, refs)
        assert result["macro_f1"] == 0.0

    def test_per_class_keys_present(self):
        preds = ["hardware", "otros"]
        refs = ["hardware", "hardware"]
        result = macro_f1(preds, refs)
        assert "per_class" in result
        assert "hardware" in result["per_class"]
        assert "macro_f1" in result

    def test_empty_returns_none(self):
        result = macro_f1([], [])
        assert result["macro_f1"] is None


class TestConfusionMatrix:
    def test_diagonal(self):
        preds = ["a", "b"]
        refs = ["a", "b"]
        cm = confusion_matrix(preds, refs)
        assert cm["a"]["a"] == 1
        assert cm["b"]["b"] == 1
        assert cm["a"]["b"] == 0

    def test_off_diagonal(self):
        preds = ["b"]
        refs = ["a"]
        cm = confusion_matrix(preds, refs)
        assert cm["a"]["b"] == 1
        assert cm["a"]["a"] == 0


class TestLatencyStats:
    def test_single(self):
        stats = latency_stats([100.0])
        assert stats["min"] == 100.0
        assert stats["max"] == 100.0
        assert stats["mean"] == 100.0

    def test_empty(self):
        stats = latency_stats([])
        assert stats["mean"] == 0.0

    def test_percentiles(self):
        vals = [float(i) for i in range(1, 101)]
        stats = latency_stats(vals)
        assert stats["p50"] == pytest.approx(50.5, abs=1.0)
        assert stats["p90"] >= 90.0


class TestBuildReport:
    def _sample_report(self):
        preds_cat = ["hardware", "otros", "hardware"]
        refs_cat = ["hardware", "hardware", "hardware"]
        preds_pri = ["alta", "media", "alta"]
        refs_pri = ["alta", "alta", "alta"]
        latencies = [500.0, 600.0, 700.0]
        return build_evaluation_report(
            scenario="B",
            predictions_categoria=preds_cat,
            references_categoria=refs_cat,
            predictions_prioridad=preds_pri,
            references_prioridad=refs_pri,
            latencies_ms=latencies,
        )

    def test_report_has_required_keys(self):
        report = self._sample_report()
        for key in ["scenario", "categoria", "prioridad", "latency_ms", "meets_target"]:
            assert key in report, f"Falta clave: {key}"

    def test_categoria_accuracy_calculated(self):
        report = self._sample_report()
        assert report["categoria"]["accuracy"] == pytest.approx(2 / 3, abs=1e-3)

    def test_meets_target_structure(self):
        report = self._sample_report()
        mt = report["meets_target"]
        assert "categoria" in mt
        assert "prioridad" in mt
        assert "latency" in mt

    def test_abstenciones_recorded(self):
        report = build_evaluation_report(
            scenario="B",
            predictions_categoria=["hardware"],
            references_categoria=["hardware"],
            predictions_prioridad=["alta"],
            references_prioridad=["alta"],
            latencies_ms=[100.0],
            abstenciones=3,
            fallos=1,
            denominador=10,
        )
        assert report["abstenciones"] == 3
        assert report["fallos"] == 1
        assert report["total_tickets"] == 10

    def test_scenario_a_baseline(self):
        # Escenario A: predicciones == referencias → accuracy 1.0
        cats = ["hardware", "otros", "correo_electronico"]
        pris = ["alta", "media", "baja"]
        report = build_evaluation_report(
            scenario="A",
            predictions_categoria=cats,
            references_categoria=cats,
            predictions_prioridad=pris,
            references_prioridad=pris,
            latencies_ms=[0.0, 0.0, 0.0],
        )
        assert report["categoria"]["accuracy"] == 1.0
        assert report["prioridad"]["accuracy"] == 1.0
