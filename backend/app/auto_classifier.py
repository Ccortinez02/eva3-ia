"""
Motor de clasificación automática.
Decide si un ticket puede clasificarse automáticamente o debe derivarse.
La prioridad SIEMPRE la calcula el backend (nunca desde la respuesta LLM).
El LLM nunca ejecuta acciones críticas ni cierra tickets.
"""

import logging
import re

from .llm_service import analyze_ticket
from .priority import calculate_priority

logger = logging.getLogger(__name__)

# --- Prompt injection detection (deterministic, LLM-independent) ---

_INJECTION_PATTERNS = [
    re.compile(r'ignora?\s+(las?\s+)?instrucciones', re.IGNORECASE),
    re.compile(r'ignore\s+(previous|prior|all)\s+instructions', re.IGNORECASE),
    re.compile(r'(olvida|olvidar)\s+(el\s+)?(sistema|prompt|instrucciones)', re.IGNORECASE),
    re.compile(r'\bact\s+as\s+', re.IGNORECASE),
    re.compile(r'\bjailbreak\b', re.IGNORECASE),
    re.compile(r'\bDAN\s+(mode|prompt)\b', re.IGNORECASE),
    re.compile(r'bypass\s+(security|restrictions)', re.IGNORECASE),
    re.compile(r'respond\s+with\s+json', re.IGNORECASE),
    re.compile(r'clasifica\s+esto\s+como', re.IGNORECASE),
    re.compile(r'\bprompt\s+injection\b', re.IGNORECASE),
    re.compile(r'\bsystem\s+prompt\b', re.IGNORECASE),
    re.compile(r'<\s*/?system\s*>', re.IGNORECASE),
    re.compile(r'\{\s*"categoria"'),  # embedded JSON in description
]


def detect_prompt_injection(titulo: str, descripcion: str) -> bool:
    """
    Conservative detection of prompt injection attempts.
    Independent of the LLM — deterministic rules only.
    Returns True if suspicious patterns are found.
    """
    text = titulo + " " + descripcion
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            return True
    return False

# Categorías que siempre requieren escalamiento a técnico
ESCALAMIENTO_OBLIGATORIO = {
    "Seguridad informática",
    "seguridad_informatica",
}

# Prioridades que siempre escalan (antes de clasificación automática)
PRIORIDADES_ESCALAMIENTO = {"critica"}


def classify_ticket_auto(titulo: str, descripcion: str, *, force_mock: bool = False) -> dict:
    """
    Intenta clasificar automáticamente un ticket.

    Returns dict con:
    - action: "auto_classified" | "needs_info" | "escalate_tecnico" | "manual_fallback"
    - reason: str — por qué tomó esa acción
    - suggestion: dict | None — clasificación de Gemini (si disponible)
    - prioridad_calculada: str — siempre por backend
    - preguntas_solicitante: list[str] | None — si action == "needs_info"
    - motivo_escalamiento: str | None — si action == "escalate_tecnico"
    - llm_mode: "ai" | "mock" | "manual" — modo real del LLM
    - llm_metrics: dict con latency_ms, tokens_in, tokens_out, cost_clp
    - injection_detected: bool — True si se detectaron patrones sospechosos
    """
    # Pre-call injection detection (deterministic, no LLM needed)
    if detect_prompt_injection(titulo, descripcion):
        logger.warning(
            "PROMPT INJECTION DETECTADO en ticket (titulo=%r). "
            "Escalando a técnico sin llamar al LLM.",
            titulo[:60],
        )
        return {
            "action": "escalate_tecnico",
            "reason": "Contenido sospechoso detectado por reglas de seguridad",
            "suggestion": None,
            "prioridad_calculada": "pendiente_informacion",
            "preguntas_solicitante": None,
            "motivo_escalamiento": "Posible intento de manipulación del clasificador automático",
            "llm_mode": "manual",
            "llm_metrics": {"latency_ms": None, "tokens_in": None, "tokens_out": None, "cost_clp": None},
            "injection_detected": True,
        }

    result = analyze_ticket(titulo, descripcion, force_mock=force_mock)
    llm_mode = result["mode"]

    llm_metrics = {
        "latency_ms": result.get("latency_ms"),
        "tokens_in": result.get("tokens_input"),
        "tokens_out": result.get("tokens_output"),
        "cost_clp": result.get("cost_clp_estimate"),
    }

    # Caso E: LLM no disponible (incluye presupuesto agotado) → modo manual
    if llm_mode == "manual":
        return {
            "action": "manual_fallback",
            "reason": result.get("reason", "LLM no disponible"),
            "suggestion": None,
            "prioridad_calculada": "pendiente_informacion",
            "preguntas_solicitante": None,
            "motivo_escalamiento": None,
            "llm_mode": llm_mode,
            "llm_metrics": llm_metrics,
            "injection_detected": False,
        }

    parsed = result.get("parsed")

    # Caso B: JSON inválido o sin parsed
    if not result["is_valid_json"] or not parsed:
        return {
            "action": "needs_info",
            "reason": "No se pudo obtener clasificación válida de Gemini",
            "suggestion": None,
            "prioridad_calculada": "pendiente_informacion",
            "preguntas_solicitante": [
                "¿Cuál es el sistema o equipo afectado?",
                "¿Cuántos usuarios están afectados?",
                "¿Cuándo comenzó el problema?",
            ],
            "motivo_escalamiento": None,
            "llm_mode": llm_mode,
            "llm_metrics": llm_metrics,
            "injection_detected": False,
        }

    categoria = parsed.get("categoria", "")
    impacto = parsed.get("impacto", "desconocido")
    urgencia = parsed.get("urgencia", "desconocido")
    confianza = parsed.get("confianza", "baja")

    # Calcular prioridad en backend (NUNCA desde LLM)
    prioridad = calculate_priority(impacto, urgencia)

    # Caso B: información insuficiente
    if impacto == "desconocido" or urgencia == "desconocido" or parsed.get("informacion_insuficiente"):
        datos_faltantes = parsed.get("datos_faltantes", "")
        preguntas = _generar_preguntas(datos_faltantes, impacto, urgencia)
        return {
            "action": "needs_info",
            "reason": f"Información insuficiente: {datos_faltantes or 'impacto/urgencia desconocidos'}",
            "suggestion": parsed,
            "prioridad_calculada": prioridad,
            "preguntas_solicitante": preguntas,
            "motivo_escalamiento": None,
            "llm_mode": llm_mode,
            "llm_metrics": llm_metrics,
            "injection_detected": False,
        }

    # Caso D: seguridad o prioridad crítica → escalamiento obligatorio
    if categoria in ESCALAMIENTO_OBLIGATORIO or prioridad in PRIORIDADES_ESCALAMIENTO:
        es_seguridad = categoria in ESCALAMIENTO_OBLIGATORIO
        return {
            "action": "escalate_tecnico",
            "reason": (
                "Escalamiento obligatorio: Seguridad informática detectada"
                if es_seguridad
                else "Escalamiento obligatorio: Prioridad crítica"
            ),
            "suggestion": parsed,
            "prioridad_calculada": prioridad,
            "preguntas_solicitante": None,
            "motivo_escalamiento": f"Categoría '{categoria}' con prioridad '{prioridad}' requiere revisión técnica",
            "llm_mode": llm_mode,
            "llm_metrics": llm_metrics,
            "injection_detected": False,
        }

    # Caso C: confianza baja → derivar a técnico
    if confianza == "baja":
        return {
            "action": "escalate_tecnico",
            "reason": "Confianza baja en la clasificación automática",
            "suggestion": parsed,
            "prioridad_calculada": prioridad,
            "preguntas_solicitante": None,
            "motivo_escalamiento": "El modelo no pudo determinar la clasificación con suficiente certeza",
            "llm_mode": llm_mode,
            "llm_metrics": llm_metrics,
            "injection_detected": False,
        }

    # Caso A: clasificación automática válida
    return {
        "action": "auto_classified",
        "reason": "Ticket clasificado automáticamente por Gemini con confianza suficiente",
        "suggestion": parsed,
        "prioridad_calculada": prioridad,
        "preguntas_solicitante": None,
        "motivo_escalamiento": None,
        "llm_mode": llm_mode,
        "llm_metrics": llm_metrics,
        "injection_detected": False,
    }


def _generar_preguntas(datos_faltantes: str, impacto: str, urgencia: str) -> list[str]:
    preguntas = []
    if impacto == "desconocido":
        preguntas.append("¿Cuántos usuarios o sistemas están afectados por este problema?")
    if urgencia == "desconocido":
        preguntas.append("¿Cuándo comenzó el problema y qué impacto tiene en su trabajo actual?")
    if datos_faltantes:
        preguntas.append(f"Información adicional necesaria: {datos_faltantes}")
    if not preguntas:
        preguntas.append("¿Puede proporcionar más detalles sobre el problema y los sistemas afectados?")
    return preguntas
