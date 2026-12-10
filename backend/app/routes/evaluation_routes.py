"""
Evaluation routes — Scenario A (manual) and Scenario B (AI-assisted).
Timing is based on real wall-clock, not automated test durations.
Reference labels are NEVER returned from these endpoints.
"""
import json
import uuid as uuid_mod
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import EvaluationSession, User
from ..priority import calculate_priority

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


# --- Schemas ---

class StartEvalRequest(BaseModel):
    evaluator_name: str
    scenario: str  # "A" or "B"
    idempotency_key: Optional[str] = None  # UUID from frontend to prevent double-start


class FinishEvalRequest(BaseModel):
    session_id: str
    categoria_seleccionada: str
    impacto_seleccionado: str
    urgencia_seleccionada: str
    resumen: str
    respuesta: str
    idempotency_key: Optional[str] = None
    # Scenario B only
    llm_latency_ms: Optional[float] = None
    llm_tokens_in: Optional[float] = None
    llm_tokens_out: Optional[float] = None
    llm_cost_clp: Optional[float] = None
    llm_categoria_sugerida: Optional[str] = None
    llm_impacto_sugerido: Optional[str] = None
    llm_urgencia_sugerida: Optional[str] = None
    correcciones_realizadas: Optional[list[str]] = None
    utilidad_respuesta: Optional[int] = None  # 1-5
    analysis_id: Optional[str] = None
    review_duration_seconds: Optional[float] = None    # Scenario B: suggestion→confirm
    llm_wait_duration_seconds: Optional[float] = None  # Scenario B: request→response


class AbortEvalRequest(BaseModel):
    session_id: str


# --- Helpers ---

def _session_response(s: EvaluationSession) -> dict:
    return {
        "session_id": s.session_id,
        "ticket_ref_id": s.ticket_ref_id,
        "evaluator_name": s.evaluator_name,
        "scenario": s.scenario,
        "start_time": s.start_time.isoformat() if s.start_time else None,
        "end_time": s.end_time.isoformat() if s.end_time else None,
        "duration_seconds": s.duration_seconds,
        "is_valid": s.is_valid,
        "is_aborted": s.is_aborted,
        "prioridad_calculada": s.prioridad_calculada,
        "categoria_seleccionada": s.categoria_seleccionada,
    }


# --- Endpoints ---

@router.post("/start/{ticket_ref_id}")
def start_evaluation(
    ticket_ref_id: str,
    body: StartEvalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("tecnico", "supervisor", "administrador")),
):
    """Start a timed evaluation session for one ticket."""
    if body.scenario not in ("A", "B"):
        raise HTTPException(status_code=422, detail="scenario debe ser 'A' o 'B'")

    # 409 if a completed valid session already exists for this ticket+evaluator+scenario
    already_done = db.query(EvaluationSession).filter(
        EvaluationSession.ticket_ref_id == ticket_ref_id,
        EvaluationSession.evaluator_email == current_user.email,
        EvaluationSession.scenario == body.scenario,
        EvaluationSession.is_valid == True,
        EvaluationSession.is_aborted == False,
    ).first()
    if already_done:
        raise HTTPException(
            status_code=409,
            detail=f"Ya existe evaluación completada para este ticket en escenario {body.scenario}. session_id={already_done.session_id}",
        )

    # Idempotency: if same key already started, return existing session
    if body.idempotency_key:
        idem_session = db.query(EvaluationSession).filter(
            EvaluationSession.idempotency_key == body.idempotency_key,
        ).first()
        if idem_session:
            return {**_session_response(idem_session), "idempotent": True}

    # Warn if an active (non-aborted, non-valid) session exists for this ticket+evaluator+scenario
    existing = db.query(EvaluationSession).filter(
        EvaluationSession.ticket_ref_id == ticket_ref_id,
        EvaluationSession.evaluator_email == current_user.email,
        EvaluationSession.scenario == body.scenario,
        EvaluationSession.is_aborted == False,
        EvaluationSession.is_valid == False,
    ).first()

    warning = None
    if existing:
        warning = f"Ya existe una sesión en progreso ({existing.session_id}). Se recomienda retomar en lugar de crear una nueva."

    session_id = str(uuid_mod.uuid4())
    session = EvaluationSession(
        evaluator_name=body.evaluator_name,
        evaluator_email=current_user.email,
        ticket_ref_id=ticket_ref_id,
        scenario=body.scenario,
        session_id=session_id,
        idempotency_key=body.idempotency_key,
        start_time=datetime.now(timezone.utc),
        is_valid=False,
        is_aborted=False,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    result = _session_response(session)
    if warning:
        result["warning"] = warning
    return result


@router.post("/finish/{ticket_ref_id}")
def finish_evaluation(
    ticket_ref_id: str,
    body: FinishEvalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("tecnico", "supervisor", "administrador")),
):
    """Finish a timed evaluation session and record the classification."""
    session = db.query(EvaluationSession).filter(
        EvaluationSession.session_id == body.session_id,
        EvaluationSession.ticket_ref_id == ticket_ref_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Sesión de evaluación no encontrada")
    if session.is_aborted:
        raise HTTPException(status_code=409, detail="La sesión fue abortada")
    if session.is_valid:
        raise HTTPException(status_code=409, detail="La sesión ya fue finalizada")

    end_time = datetime.now(timezone.utc)
    start = session.start_time
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    duration = (end_time - start).total_seconds()
    if duration < 0:
        duration = 0.0

    # Priority always from backend matrix
    prioridad = calculate_priority(body.impacto_seleccionado, body.urgencia_seleccionada)

    session.end_time = end_time
    session.duration_seconds = duration
    session.categoria_seleccionada = body.categoria_seleccionada
    session.impacto_seleccionado = body.impacto_seleccionado
    session.urgencia_seleccionada = body.urgencia_seleccionada
    session.prioridad_calculada = prioridad
    session.resumen = body.resumen
    session.respuesta = body.respuesta
    session.is_valid = True

    # Scenario B fields
    if session.scenario == "B":
        session.llm_latency_ms = body.llm_latency_ms
        session.llm_tokens_in = body.llm_tokens_in
        session.llm_tokens_out = body.llm_tokens_out
        session.llm_cost_clp = body.llm_cost_clp
        session.llm_categoria_sugerida = body.llm_categoria_sugerida
        session.llm_impacto_sugerido = body.llm_impacto_sugerido
        session.llm_urgencia_sugerida = body.llm_urgencia_sugerida
        session.correcciones_realizadas = json.dumps(body.correcciones_realizadas or [])
        session.utilidad_respuesta = body.utilidad_respuesta
        session.analysis_id = body.analysis_id
        session.review_duration_seconds = body.review_duration_seconds
        session.llm_wait_duration_seconds = body.llm_wait_duration_seconds

    db.commit()
    db.refresh(session)
    return _session_response(session)


@router.post("/abort/{ticket_ref_id}")
def abort_evaluation(
    ticket_ref_id: str,
    body: AbortEvalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("tecnico", "supervisor", "administrador")),
):
    """Abort a session without recording a result."""
    session = db.query(EvaluationSession).filter(
        EvaluationSession.session_id == body.session_id,
        EvaluationSession.ticket_ref_id == ticket_ref_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    session.is_aborted = True
    db.commit()
    return {"ok": True, "session_id": body.session_id, "is_aborted": True}


@router.get("/sessions")
def list_sessions(
    scenario: Optional[str] = None,
    evaluator: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """List all valid evaluation sessions (supervisor/admin only)."""
    q = db.query(EvaluationSession).filter(EvaluationSession.is_valid == True)
    if scenario:
        q = q.filter(EvaluationSession.scenario == scenario)
    if evaluator:
        q = q.filter(EvaluationSession.evaluator_name == evaluator)
    sessions = q.all()
    return [_session_response(s) for s in sessions]


@router.get("/summary")
def get_evaluation_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Return aggregated stats for both scenarios — only real measurements."""
    def _stats(sessions: list[EvaluationSession]) -> dict:
        durations = [s.duration_seconds for s in sessions if s.duration_seconds is not None and s.duration_seconds >= 0]
        if not durations:
            return {"count": len(sessions), "mean_duration_s": None, "status": "Sin mediciones"}
        mean = sum(durations) / len(durations)
        return {
            "count": len(sessions),
            "mean_duration_s": round(mean, 2),
            "min_duration_s": round(min(durations), 2),
            "max_duration_s": round(max(durations), 2),
            "status": "Con mediciones",
        }

    a_sessions = db.query(EvaluationSession).filter(
        EvaluationSession.scenario == "A", EvaluationSession.is_valid == True
    ).all()
    b_sessions = db.query(EvaluationSession).filter(
        EvaluationSession.scenario == "B", EvaluationSession.is_valid == True
    ).all()

    b_latencies = [s.llm_latency_ms for s in b_sessions if s.llm_latency_ms is not None]

    summary = {
        "scenario_a": _stats(a_sessions),
        "scenario_b": {**_stats(b_sessions), "llm_mean_latency_ms": round(sum(b_latencies)/len(b_latencies), 1) if b_latencies else None},
        "note": "Solo mediciones humanas reales. No incluye tiempos de tests automatizados.",
    }
    return summary
