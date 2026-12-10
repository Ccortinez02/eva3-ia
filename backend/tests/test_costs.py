"""
Tests for cost estimation — tariffs from project docs etapas 1 y 2.
Gemini Flash Lite: $0.25/M input, $1.50/M output, 1 USD = 1000 CLP.
Free Tier = $0 effective; these functions calculate the EQUIVALENT paid-tier cost.
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from app.llm_service import estimate_cost_clp


def test_cost_500_input_230_output():
    # 500×0.25/1M + 230×1.50/1M = 0.000125 + 0.000345 = 0.000470 USD × 1000 = 0.470 CLP
    cost = estimate_cost_clp(500, 230)
    assert cost is not None
    assert abs(cost - 0.470) < 0.001, f"Expected ~0.470 CLP, got {cost}"


def test_cost_zero_tokens():
    cost = estimate_cost_clp(0, 0)
    assert cost == 0.0


def test_cost_none_input():
    assert estimate_cost_clp(None, 230) is None


def test_cost_none_output():
    assert estimate_cost_clp(500, None) is None


def test_cost_none_both():
    assert estimate_cost_clp(None, None) is None


def test_cost_budget_per_ticket_typical():
    # 1000 tokens entrada + 300 salida → bien por debajo de 3 CLP (meta académica)
    cost = estimate_cost_clp(1000, 300)
    assert cost is not None
    assert cost < 3.0, f"Cost {cost} CLP exceeds academic target of 3 CLP/ticket"


def test_cost_equivalent_note_free_tier():
    # La función retorna costo equivalente (no $0 de Free Tier)
    cost = estimate_cost_clp(500, 230)
    assert cost is not None  # always returns a value when tokens are known
    assert cost > 0.0        # positive equivalent cost


def test_cost_ratio_output_heavier():
    # Output is 6× more expensive per token than input (1.50 vs 0.25)
    cost_in_only = estimate_cost_clp(1_000_000, 0)   # 0.25 CLP
    cost_out_only = estimate_cost_clp(0, 1_000_000)  # 1.50 CLP
    assert cost_out_only is not None
    assert cost_in_only is not None
    assert abs(cost_out_only / cost_in_only - 6.0) < 0.001


def test_cost_1000_tickets_budget():
    # 1000 tickets × promedio (500in+230out) debe caber en budget de 2000 CLP API
    cost_per_ticket = estimate_cost_clp(500, 230)
    assert cost_per_ticket is not None
    total_1000 = cost_per_ticket * 1000
    assert total_1000 < 2000.0, f"1000 tickets would cost {total_1000:.2f} CLP > budget 2000 CLP"
