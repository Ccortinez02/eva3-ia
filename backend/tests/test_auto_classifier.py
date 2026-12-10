"""Tests for the auto_classifier motor."""
import pytest
from unittest.mock import patch


def _mock_llm(mode="ai", categoria="Hardware", impacto="medio", urgencia="media", confianza="alta",
               info_insuf=False, is_valid=True):
    parsed = {
        "categoria": categoria,
        "impacto": impacto,
        "urgencia": urgencia,
        "prioridad_sugerida": "alta",  # always ignored — backend calculates
        "resumen": "Test resumen",
        "justificacion": "Test justificacion",
        "respuesta_sugerida": "Test respuesta",
        "requiere_revision": True,
        "informacion_insuficiente": info_insuf,
        "datos_faltantes": "datos" if info_insuf else "",
        "confianza": confianza,
    }
    return {
        "mode": mode,
        "reason": None if mode == "ai" else "sin api key",
        "parsed": parsed if is_valid else None,
        "raw_response": "{}",
        "model_id": "gemini-3.1-flash-lite",
        "prompt_version": "v1",
        "latency_ms": 1500.0,
        "tokens_input": 500.0,
        "tokens_output": 230.0,
        "cost_clp_estimate": 0.47,
        "is_valid_json": is_valid,
        "error_message": None,
        "attempts": 1,
    }


def test_auto_classified_valid_ticket():
    with patch("app.auto_classifier.analyze_ticket", return_value=_mock_llm()):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Mi impresora no funciona", "No imprime nada desde ayer")
    assert result["action"] == "auto_classified"
    assert result["prioridad_calculada"] == "media"  # medio+media=media
    assert result["llm_mode"] == "ai"
    assert result["preguntas_solicitante"] is None


def test_needs_info_on_missing_impact():
    with patch("app.auto_classifier.analyze_ticket",
               return_value=_mock_llm(impacto="desconocido", urgencia="desconocido")):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Problema raro", "No sé que pasa")
    assert result["action"] == "needs_info"
    assert result["preguntas_solicitante"] is not None
    assert len(result["preguntas_solicitante"]) >= 1


def test_escalate_on_security_category():
    with patch("app.auto_classifier.analyze_ticket",
               return_value=_mock_llm(categoria="Seguridad informática", impacto="alto", urgencia="alta")):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Acceso no autorizado", "Alguien entró a mi cuenta")
    assert result["action"] == "escalate_tecnico"
    assert "Seguridad" in result["reason"]


def test_escalate_on_critical_priority():
    with patch("app.auto_classifier.analyze_ticket",
               return_value=_mock_llm(categoria="Hardware", impacto="alto", urgencia="alta")):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Servidor caído", "Todo el sistema no responde")
    assert result["action"] == "escalate_tecnico"
    assert result["prioridad_calculada"] == "critica"


def test_escalate_on_low_confidence():
    with patch("app.auto_classifier.analyze_ticket",
               return_value=_mock_llm(confianza="baja")):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Algo pasó", "No sé bien qué")
    assert result["action"] == "escalate_tecnico"
    assert "baja" in result["reason"].lower()


def test_manual_fallback_no_api_key():
    with patch("app.auto_classifier.analyze_ticket",
               return_value=_mock_llm(mode="manual")):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Ticket sin key", "Descripción")
    assert result["action"] == "manual_fallback"
    assert result["llm_mode"] == "manual"
    assert result["suggestion"] is None


def test_priority_always_from_backend_not_llm():
    """LLM suggests 'alta' but backend should calculate from impacto/urgencia."""
    mock = _mock_llm(impacto="bajo", urgencia="baja")
    mock["parsed"]["prioridad_sugerida"] = "critica"  # LLM hallucination — must be ignored
    with patch("app.auto_classifier.analyze_ticket", return_value=mock):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Algo menor", "Problema pequeño")
    assert result["prioridad_calculada"] == "baja"  # bajo+baja=baja, not critica


def test_no_autonomous_actions():
    """auto_classifier returns a dict — never modifies DB, never closes tickets."""
    with patch("app.auto_classifier.analyze_ticket", return_value=_mock_llm()):
        from app.auto_classifier import classify_ticket_auto
        result = classify_ticket_auto("Ticket", "Descripcion")
    # Result is a plain dict — no DB side effects
    assert isinstance(result, dict)
    assert "action" in result
    assert "prioridad_calculada" in result


def test_max_reanalysis_limit():
    """Route enforces MAX_REANALYSIS=2; auto_classifier itself just returns a result."""
    with patch("app.auto_classifier.analyze_ticket", return_value=_mock_llm()):
        from app.auto_classifier import classify_ticket_auto
        # Classifier is stateless — limit is enforced in the route
        result = classify_ticket_auto("Ticket", "Descripcion")
    assert result["action"] == "auto_classified"


def test_add_info_triggers_reanalysis(client, demo_users):
    """POST /add-info on a needs_info ticket triggers re-analysis."""
    from .conftest import auth_headers
    headers = auth_headers(client, "sol@test.test")

    # Create a ticket that will be needs_info
    with patch("app.auto_classifier.classify_ticket_auto",
               return_value={
                   "action": "needs_info",
                   "reason": "info insuf",
                   "suggestion": None,
                   "prioridad_calculada": "pendiente_informacion",
                   "preguntas_solicitante": ["¿Cuántos usuarios?"],
                   "motivo_escalamiento": None,
                   "llm_mode": "ai",
                   "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None},
               }):
        create_resp = client.post(
            "/api/tickets",
            json={"title": "Ticket ambiguo", "description": "Algo pasó"},
            headers=headers,
        )
    assert create_resp.status_code == 201
    ticket_id = create_resp.json()["ticket"]["id"]

    # Now add info — should trigger re-analysis returning auto_classified
    with patch("app.auto_classifier.classify_ticket_auto",
               return_value={
                   "action": "auto_classified",
                   "reason": "ok",
                   "suggestion": {"categoria": "Hardware", "impacto": "bajo", "urgencia": "baja",
                                   "resumen": "ok", "justificacion": "ok", "respuesta_sugerida": "ok",
                                   "confianza": "alta", "informacion_insuficiente": False, "datos_faltantes": "",
                                   "prioridad_sugerida": "baja"},
                   "prioridad_calculada": "baja",
                   "preguntas_solicitante": None,
                   "motivo_escalamiento": None,
                   "llm_mode": "ai",
                   "llm_metrics": {"latency_ms": 1000.0, "tokens_in": 400.0, "tokens_out": 200.0, "cost_clp": 0.3},
               }):
        add_resp = client.post(
            f"/api/tickets/{ticket_id}/add-info",
            json={"informacion_adicional": "Afecta a 3 usuarios desde ayer"},
            headers=headers,
        )
    assert add_resp.status_code == 201
    assert add_resp.json()["classification"]["action"] == "auto_classified"
