"""Tests for metrics formula correctness, edge cases, and zero-denominator safety."""
import pytest
from evaluation.metrics import accuracy, macro_f1, reduction_pct, consistency_rate, accuracy_float
from app.llm_service import estimate_cost_clp


def test_accuracy_zero_denominator_returns_none():
    result = accuracy([], [])
    assert result["value"] is None
    assert result["denominator"] == 0
    assert "Sin datos" in result["note"]


def test_accuracy_perfect():
    result = accuracy(["a", "b", "c"], ["a", "b", "c"])
    assert result["value"] == 1.0
    assert result["numerator"] == 3
    assert result["denominator"] == 3


def test_accuracy_partial():
    result = accuracy(["a", "b", "x"], ["a", "b", "c"])
    assert result["value"] == pytest.approx(2 / 3, abs=1e-4)
    assert result["numerator"] == 2


def test_accuracy_mismatched_lengths_raises():
    with pytest.raises(ValueError):
        accuracy(["a"], ["a", "b"])


def test_macro_f1_handles_zero_support_class():
    """A class that appears only in predictions (not references) must be in zero_support_classes."""
    preds = ["a", "a", "z"]   # "z" appears as prediction but not as reference
    refs =  ["a", "b", "b"]
    result = macro_f1(preds, refs)
    assert "z" in result["zero_support_classes"]
    # macro_f1 value computed only over classes with support
    assert result["macro_f1"] is not None


def test_macro_f1_zero_denominator_returns_none():
    result = macro_f1([], [])
    assert result["macro_f1"] is None
    assert result["denominator"] == 0


def test_macro_f1_perfect():
    preds = ["a", "b", "a", "b"]
    refs  = ["a", "b", "a", "b"]
    result = macro_f1(preds, refs)
    assert result["macro_f1"] == pytest.approx(1.0, abs=1e-4)


def test_reduction_pct_zero_before_returns_none():
    result = reduction_pct(0.0, 10.0)
    assert result["value"] is None
    assert "cero" in result["note"].lower() or "denominador" in result["note"].lower()


def test_reduction_pct_none_inputs():
    assert reduction_pct(None, 5.0)["value"] is None
    assert reduction_pct(10.0, None)["value"] is None
    assert reduction_pct(None, None)["value"] is None


def test_reduction_pct_correct_calculation():
    result = reduction_pct(100.0, 40.0)
    assert result["value"] == pytest.approx(60.0, abs=0.01)


def test_consistency_rate_perfect_pairs():
    pairs = [("a", "a"), ("b", "b"), ("c", "c")]
    result = consistency_rate(pairs)
    assert result["value"] == 1.0
    assert result["pairs_consistent"] == 3
    assert result["pairs_tested"] == 3


def test_consistency_rate_mixed_pairs():
    pairs = [("a", "a"), ("b", "c"), ("d", "d")]
    result = consistency_rate(pairs)
    assert result["value"] == pytest.approx(2 / 3, abs=1e-4)
    assert result["pairs_consistent"] == 2


def test_consistency_rate_empty():
    result = consistency_rate([])
    assert result["value"] is None
    assert result["pairs_tested"] == 0


def test_llm_accuracy_vs_final_accuracy_distinct():
    """LLM-suggested classification vs human-confirmed can differ — test both."""
    llm_preds  = ["hardware", "correo_electronico", "otros"]
    human_preds = ["hardware", "accesos_autenticacion", "otros"]  # human corrected ticket 2
    refs        = ["hardware", "accesos_autenticacion", "otros"]

    llm_acc = accuracy(llm_preds, refs)
    human_acc = accuracy(human_preds, refs)
    assert human_acc["value"] > llm_acc["value"]


def test_cost_calculation_free_tier_note():
    """estimate_cost_clp returns equivalent paid-tier cost (not $0 for free tier)."""
    cost = estimate_cost_clp(500, 230)
    assert cost is not None
    # 500*0.25/1M + 230*1.50/1M = 0.000470 USD × 1000 = 0.470 CLP
    assert abs(cost - 0.470) < 0.01


def test_cost_none_tokens():
    assert estimate_cost_clp(None, None) is None
    assert estimate_cost_clp(500, None) is None
    assert estimate_cost_clp(None, 230) is None


def test_cost_zero_tokens():
    assert estimate_cost_clp(0, 0) == pytest.approx(0.0)


def test_cost_budget_constraint():
    """Cost for typical ticket (1000 in, 300 out) must be under 3 CLP."""
    cost = estimate_cost_clp(1000, 300)
    assert cost < 3.0
