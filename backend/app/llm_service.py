"""
LLM integration service — Gemini via google-genai SDK.

Design constraints from CLAUDE.md and sprint specs:
- Never execute commands, modify infra, change permissions, close tickets autonomously
- Priority is always calculated by backend matrix, never from LLM output
- All calls must be pre-authorized and budget-checked
- If API key missing or any failure: return None (fall back to manual mode)
- requiere_revision is always True — human review mandatory
"""

import json
import logging
import re
import time
import threading
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from pydantic import ValidationError

from .config import settings
from .schemas import LLMSuggestionParsed

logger = logging.getLogger(__name__)


class BudgetExceededError(Exception):
    """Raised when accumulated equivalent cost reaches the configured API budget limit."""

# PII filter patterns — applied before sending to LLM
_PII_PATTERNS = [
    # RUT con o sin puntos: 12.345.678-9 o 12345678-9
    (re.compile(r'\b\d{1,2}(?:\.\d{3}){0,2}\.\d{3}-[\dkK]\b|\b\d{7,8}-[\dkK]\b'), '[RUT]'),
    (re.compile(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'), '[EMAIL]'),
    (re.compile(r'\b(?:\+?56)?[ -]?[29]\d{8}\b'), '[TELEFONO]'),
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'), '[IP]'),
    (re.compile(r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b'), '[UUID]'),
    # Contraseñas: "password: X", "password=X", "mi contraseña es X", "clave: X"
    (re.compile(r'\bpassword\s*[:=]\s*\S+', re.IGNORECASE), 'password:[REDACTED]'),
    (re.compile(r'\btoken\s*[:=]\s*\S+', re.IGNORECASE), 'token:[REDACTED]'),
    (re.compile(r'\bcontraseña\s+(?:es|:)\s*\S+', re.IGNORECASE), 'contraseña:[REDACTED]'),
    (re.compile(r'\bclave\s*[:=]\s*\S+', re.IGNORECASE), 'clave:[REDACTED]'),
]

PROMPT_DIR = Path(__file__).parent / "prompts"


def filter_pii(text: str) -> str:
    """Remove known PII patterns from text before sending to LLM."""
    for pattern, replacement in _PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def get_active_prompt_version() -> str:
    return settings.prompt_version


def load_prompt_template() -> str:
    path = PROMPT_DIR / settings.active_prompt_file
    if path.exists():
        return path.read_text(encoding="utf-8")
    raise FileNotFoundError(f"Prompt file not found: {path}")


# --- Budget Control ---

def get_accumulated_cost_clp() -> float:
    """
    Returns the accumulated EQUIVALENT cost in CLP from api_logs.
    Free Tier: effective cost is always $0, but we track the equivalent
    to project future paid-tier costs and enforce the academic budget limit.
    Returns 0.0 if DB is not available or table is empty.
    """
    try:
        from .database import SessionLocal
        from .models import APILog
        from sqlalchemy import func as sa_func
        db = SessionLocal()
        try:
            total = db.query(sa_func.coalesce(sa_func.sum(APILog.cost_clp_estimate), 0.0)).scalar()
            return float(total or 0.0)
        finally:
            db.close()
    except Exception:
        return 0.0


def check_budget_before_call() -> None:
    """
    Checks whether the accumulated equivalent cost has reached the API budget limit.
    Logs a WARNING at 90% consumption.
    Raises BudgetExceededError at 100% — caller should fall back to manual mode.
    NOTE: Does NOT block if running on Free Tier (effective cost = $0),
    but always records the equivalent cost so this check works correctly
    when transitioning to a paid tier.
    """
    limit = settings.budget_clp_api  # 2000 CLP by default
    accumulated = get_accumulated_cost_clp()
    pct = (accumulated / limit * 100) if limit > 0 else 0.0

    if pct >= 100.0:
        logger.error(
            "PRESUPUESTO API AGOTADO: %.2f / %.2f CLP equivalentes (%.1f%%). "
            "Activando modo manual. (Costo efectivo Free Tier = $0)",
            accumulated, limit, pct,
        )
        raise BudgetExceededError(
            f"Presupuesto API agotado: {accumulated:.2f}/{limit:.2f} CLP equivalentes"
        )
    if pct >= 90.0:
        logger.warning(
            "ADVERTENCIA PRESUPUESTO: %.2f / %.2f CLP equivalentes (%.1f%% usado). "
            "(Costo efectivo Free Tier = $0)",
            accumulated, limit, pct,
        )


# --- Circuit Breaker ---

class CircuitBreaker:
    """Simple in-memory circuit breaker."""

    def __init__(self, threshold: int, reset_seconds: float):
        self._threshold = threshold
        self._reset_seconds = reset_seconds
        self._failures = 0
        self._opened_at: Optional[float] = None
        self._lock = threading.Lock()

    @property
    def is_open(self) -> bool:
        with self._lock:
            if self._opened_at is None:
                return False
            elapsed = time.monotonic() - self._opened_at
            if elapsed >= self._reset_seconds:
                self._failures = 0
                self._opened_at = None
                return False
            return True

    def record_failure(self):
        with self._lock:
            self._failures += 1
            if self._failures >= self._threshold:
                self._opened_at = time.monotonic()

    def record_success(self):
        with self._lock:
            self._failures = 0
            self._opened_at = None


_circuit_breaker = CircuitBreaker(
    threshold=settings.llm_circuit_breaker_threshold,
    reset_seconds=settings.llm_circuit_breaker_reset_seconds,
)


# --- Mock LLM (used when no API key) ---

class MockLLMResponse:
    """Returns a clearly-marked mock response for testing without API key."""

    def build(self, titulo: str, descripcion: str) -> dict:
        return {
            "categoria": "Otros",
            "impacto": "desconocido",
            "urgencia": "desconocido",
            "prioridad_sugerida": "pendiente_informacion",
            "resumen": f"[MOCK] {titulo[:100]}",
            "justificacion": "Respuesta simulada — no hay API key configurada. Revisión humana obligatoria.",
            "respuesta_sugerida": "Esta es una respuesta simulada. Configure GEMINI_API_KEY para activar el asistente real.",
            "requiere_revision": True,
            "informacion_insuficiente": True,
            "datos_faltantes": "API key no configurada",
        }


# --- Cost estimation ---

def estimate_cost_clp(tokens_input: Optional[float], tokens_output: Optional[float]) -> Optional[float]:
    """
    Estimates the EQUIVALENT cost in CLP using tariffs from project docs (etapas 1 y 2).
    Gemini Flash Lite: $0.25/M tokens entrada, $1.50/M tokens salida.
    Tipo de cambio referencial: 1 USD = 1000 CLP (settings.budget_usd_per_clp = 0.001).

    NOTA: Si se usa Free Tier, el costo efectivo es $0. Este valor es el costo equivalente
    en modalidad pagada, útil para proyectar costos a escala.

    Verificación: 500 entrada + 230 salida →
      (500×0.25 + 230×1.50) / 1_000_000 USD × 1000 CLP/USD = 0.470 CLP

    Returns None if token counts unknown.
    """
    if tokens_input is None or tokens_output is None:
        return None
    cost_usd = (
        (tokens_input / 1_000_000) * settings.llm_cost_per_m_input_usd
        + (tokens_output / 1_000_000) * settings.llm_cost_per_m_output_usd
    )
    return cost_usd * (1.0 / settings.budget_usd_per_clp)


# --- Main service function ---

def analyze_ticket(
    titulo: str,
    descripcion: str,
    *,
    force_mock: bool = False,
) -> dict:
    """
    Analyze a support ticket using the LLM.

    Returns a dict with keys:
      - mode: "ai" | "mock" | "manual"
      - reason: why mock/manual was used (if applicable)
      - parsed: LLMSuggestionParsed dict or None
      - raw_response: str or None
      - model_id: str
      - prompt_version: str
      - latency_ms: float or None
      - tokens_input: float or None
      - tokens_output: float or None
      - cost_clp_estimate: float or None
      - is_valid_json: bool
      - error_message: str or None
      - attempts: int
    """
    api_key = settings.gemini_api_key.strip()

    # Use mock if forced or no API key
    if force_mock or not api_key:
        mock = MockLLMResponse()
        result = mock.build(titulo, descripcion)
        return {
            "mode": "mock",
            "reason": "Sin API key configurada. Usando respuesta simulada.",
            "parsed": result,
            "raw_response": json.dumps(result, ensure_ascii=False),
            "model_id": "mock",
            "prompt_version": get_active_prompt_version(),
            "latency_ms": 0.0,
            "tokens_input": None,
            "tokens_output": None,
            "cost_clp_estimate": None,
            "is_valid_json": True,
            "error_message": None,
            "attempts": 1,
        }

    # Budget check — raises BudgetExceededError if limit reached
    try:
        check_budget_before_call()
    except BudgetExceededError as e:
        return {
            "mode": "manual",
            "reason": str(e),
            "parsed": None,
            "raw_response": None,
            "model_id": settings.gemini_model_id,
            "prompt_version": get_active_prompt_version(),
            "latency_ms": None,
            "tokens_input": None,
            "tokens_output": None,
            "cost_clp_estimate": None,
            "is_valid_json": False,
            "error_message": "budget_exceeded",
            "attempts": 0,
        }

    # Circuit breaker check
    if _circuit_breaker.is_open:
        return {
            "mode": "manual",
            "reason": "Circuit breaker abierto — demasiados fallos consecutivos. Modo manual activo.",
            "parsed": None,
            "raw_response": None,
            "model_id": settings.gemini_model_id,
            "prompt_version": get_active_prompt_version(),
            "latency_ms": None,
            "tokens_input": None,
            "tokens_output": None,
            "cost_clp_estimate": None,
            "is_valid_json": False,
            "error_message": "circuit_breaker_open",
            "attempts": 0,
        }

    # Filter PII before sending
    titulo_filtered = filter_pii(titulo)
    descripcion_filtered = filter_pii(descripcion)

    # Load prompt
    try:
        template = load_prompt_template()
    except FileNotFoundError as e:
        return _manual_fallback(str(e), 0)

    prompt_text = template.replace("{titulo}", titulo_filtered).replace("{descripcion}", descripcion_filtered)

    attempts = 0
    last_error = None
    global_start = time.monotonic()

    while attempts < settings.llm_max_retries + 1:
        elapsed = time.monotonic() - global_start
        remaining = settings.llm_global_timeout_seconds - elapsed
        if remaining <= 0:
            break

        attempts += 1
        t0 = time.monotonic()

        try:
            from google import genai  # type: ignore
            from google.genai import types  # type: ignore

            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=settings.gemini_model_id,
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    max_output_tokens=settings.llm_max_output_tokens,
                    temperature=0.1,
                ),
            )

            latency_ms = (time.monotonic() - t0) * 1000

            raw = ""
            if response.candidates and response.candidates[0].content.parts:
                raw = response.candidates[0].content.parts[0].text or ""

            tokens_in = None
            tokens_out = None
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens_in = getattr(response.usage_metadata, "prompt_token_count", None)
                tokens_out = getattr(response.usage_metadata, "candidates_token_count", None)

            cost = estimate_cost_clp(tokens_in, tokens_out)

            # Validate JSON
            parsed = _parse_and_validate(raw)
            if parsed is None:
                _circuit_breaker.record_failure()
                last_error = "invalid_json_response"
                continue

            _circuit_breaker.record_success()
            return {
                "mode": "ai",
                "reason": None,
                "parsed": parsed,
                "raw_response": raw,
                "model_id": settings.gemini_model_id,
                "prompt_version": get_active_prompt_version(),
                "latency_ms": latency_ms,
                "tokens_input": float(tokens_in) if tokens_in is not None else None,
                "tokens_output": float(tokens_out) if tokens_out is not None else None,
                "cost_clp_estimate": cost,
                "is_valid_json": True,
                "error_message": None,
                "attempts": attempts,
            }

        except Exception as e:
            latency_ms = (time.monotonic() - t0) * 1000
            err_str = type(e).__name__
            last_error = err_str
            _circuit_breaker.record_failure()

            # Non-retriable errors
            if any(x in err_str.lower() for x in ("auth", "permission", "credential", "400", "401", "403", "404")):
                break

            # Check remaining time before retry
            remaining = settings.llm_global_timeout_seconds - (time.monotonic() - global_start)
            if remaining < settings.llm_timeout_seconds and attempts < settings.llm_max_retries + 1:
                break

    return _manual_fallback(last_error or "unknown_error", attempts)


def _manual_fallback(error: str, attempts: int) -> dict:
    return {
        "mode": "manual",
        "reason": f"LLM no disponible ({error}). Clasifique manualmente.",
        "parsed": None,
        "raw_response": None,
        "model_id": settings.gemini_model_id,
        "prompt_version": get_active_prompt_version(),
        "latency_ms": None,
        "tokens_input": None,
        "tokens_output": None,
        "cost_clp_estimate": None,
        "is_valid_json": False,
        "error_message": error,
        "attempts": attempts,
    }


def _parse_and_validate(raw: str) -> Optional[dict]:
    """
    Parse raw LLM string as JSON and validate against LLMSuggestionParsed schema.
    Returns None if invalid.
    """
    if not raw or not raw.strip():
        return None
    try:
        data = json.loads(raw.strip())
        validated = LLMSuggestionParsed.model_validate(data)
        # requiere_revision MUST be true; enforce it
        result = validated.model_dump()
        result["requiere_revision"] = True
        return result
    except (json.JSONDecodeError, ValidationError):
        return None
