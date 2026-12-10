from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Ticket, AIAnalysis, APILog
from ..auth import get_current_user, require_role
from ..schemas import AnalyzeResponse, AIAnalysisOut
from ..llm_service import analyze_ticket
from ..priority import calculate_priority
from ..database import utcnow_fn

router = APIRouter(prefix="/api/tickets", tags=["analysis"])

ANALYZE_ROLES = ("tecnico", "supervisor", "administrador")


@router.post("/{ticket_id}/analyze", response_model=AnalyzeResponse)
def request_analysis(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(*ANALYZE_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")

    # Ticket must be persisted before LLM call
    if ticket.status == "recibido":
        ticket.status = "en_revision"
        db.flush()

    result = analyze_ticket(ticket.title, ticket.description)

    parsed = result.get("parsed") or {}

    analysis = AIAnalysis(
        ticket_id=ticket.id,
        model_id=result["model_id"],
        prompt_version=result["prompt_version"],
        raw_response=result.get("raw_response"),
        parsed_categoria=parsed.get("categoria"),
        parsed_impacto=parsed.get("impacto"),
        parsed_urgencia=parsed.get("urgencia"),
        parsed_resumen=parsed.get("resumen"),
        parsed_respuesta=parsed.get("respuesta_sugerida"),
        parsed_justificacion=parsed.get("justificacion"),
        parsed_confianza=parsed.get("confianza"),
        parsed_requiere_revision=parsed.get("requiere_revision", True),
        parsed_informacion_insuficiente=parsed.get("informacion_insuficiente", False),
        parsed_datos_faltantes=parsed.get("datos_faltantes"),
        is_valid_json=result["is_valid_json"],
        latency_ms=result.get("latency_ms"),
        tokens_input=result.get("tokens_input"),
        tokens_output=result.get("tokens_output"),
        cost_clp_estimate=result.get("cost_clp_estimate"),
        error_message=result.get("error_message"),
        attempts=float(result.get("attempts", 1)),
    )
    db.add(analysis)

    log = APILog(
        endpoint=f"/api/tickets/{ticket_id}/analyze",
        model_id=result["model_id"],
        prompt_version=result["prompt_version"],
        tokens_input=result.get("tokens_input"),
        tokens_output=result.get("tokens_output"),
        latency_ms=result.get("latency_ms"),
        cost_clp_estimate=result.get("cost_clp_estimate"),
        success=result["mode"] in ("ai", "mock"),
        error_code=result.get("error_message"),
    )
    db.add(log)
    db.commit()
    db.refresh(analysis)

    mode = result["mode"]

    # Calculate priority deterministically from backend matrix — never from LLM output
    prioridad = None
    if parsed.get("impacto") and parsed.get("urgencia"):
        prioridad = calculate_priority(parsed["impacto"], parsed["urgencia"])

    if mode == "manual":
        return AnalyzeResponse(
            mode="manual",
            reason=result.get("reason"),
            analysis=None,
            requires_human_review=True,
            prioridad_calculada=None,
            message="LLM no disponible. Clasifique manualmente.",
        )

    return AnalyzeResponse(
        mode=mode,
        reason=result.get("reason"),
        analysis=AIAnalysisOut.model_validate(analysis),
        requires_human_review=True,
        prioridad_calculada=prioridad,
        message="Sugerencia del asistente IA. Revisión humana obligatoria antes de confirmar.",
    )


@router.get("/{ticket_id}/analysis", response_model=list[AIAnalysisOut])
def get_analyses(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(*ANALYZE_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    analyses = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.ticket_id == ticket_id)
        .order_by(AIAnalysis.created_at.desc())
        .all()
    )
    return [AIAnalysisOut.model_validate(a) for a in analyses]
