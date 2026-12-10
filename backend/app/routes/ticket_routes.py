import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from ..database import get_db
from ..models import Ticket, HumanDecision, DecisionHistory, User, AIAnalysis, APILog, InfoRequest
from ..auth import get_current_user, require_role
from ..priority import calculate_priority
from ..schemas import (
    TicketCreate, TicketOut, TicketListOut,
    ReviewCreate, ReviewUpdate, DecisionOut,
    HistoryEntryOut, StartClassificationRequest, FinishClassificationRequest,
    UserOut, TicketCreateResponse, AutoClassificationResult,
    AddInfoRequest, InfoRequestOut, ClassificationResultOut, AIAnalysisOut,
)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

ALLOWED_REVIEWER_ROLES = ("tecnico", "supervisor", "administrador")
HISTORY_VIEWER_ROLES = ("tecnico", "supervisor", "administrador")


def _assert_ticket_access(ticket: Ticket, current_user: User):
    if current_user.role == "solicitante" and ticket.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso denegado")


@router.post("", status_code=201, response_model=TicketCreateResponse)
def create_ticket(
    body: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from ..auto_classifier import classify_ticket_auto

    ticket = Ticket(
        author_id=current_user.id,
        title=body.title,
        description=body.description,
        mode="auto",
    )
    db.add(ticket)
    db.flush()
    db.add(DecisionHistory(
        ticket_id=ticket.id,
        actor_id=current_user.id,
        action="creado",
        field_changed="status",
        new_value="recibido",
    ))
    db.commit()
    db.refresh(ticket)

    # Auto classification after ticket is persisted
    cls_result = classify_ticket_auto(ticket.title, ticket.description)
    action = cls_result["action"]

    # Save AIAnalysis
    parsed = cls_result.get("suggestion") or {}
    llm_m = cls_result["llm_metrics"]
    analysis = AIAnalysis(
        ticket_id=ticket.id,
        model_id=cls_result["llm_mode"],
        prompt_version="auto_v1",
        raw_response=json.dumps(parsed, ensure_ascii=False) if parsed else None,
        parsed_categoria=parsed.get("categoria"),
        parsed_impacto=parsed.get("impacto"),
        parsed_urgencia=parsed.get("urgencia"),
        parsed_resumen=parsed.get("resumen"),
        parsed_respuesta=parsed.get("respuesta_sugerida"),
        parsed_justificacion=parsed.get("justificacion"),
        parsed_confianza=parsed.get("confianza"),
        parsed_requiere_revision=True,
        parsed_informacion_insuficiente=parsed.get("informacion_insuficiente", False),
        parsed_datos_faltantes=parsed.get("datos_faltantes"),
        is_valid_json=parsed != {},
        latency_ms=llm_m.get("latency_ms"),
        tokens_input=llm_m.get("tokens_in"),
        tokens_output=llm_m.get("tokens_out"),
        cost_clp_estimate=llm_m.get("cost_clp"),
        attempts=1.0,
    )
    db.add(analysis)

    # Update ticket status and auto-classification fields
    ticket.is_auto_classified = (action == "auto_classified")
    ticket.auto_classification_action = action

    if action == "auto_classified":
        ticket.status = "clasificado"
        # Save auto decision
        prioridad = cls_result["prioridad_calculada"]
        db.add(HumanDecision(
            ticket_id=ticket.id,
            reviewer_id=current_user.id,
            category=_normalize_category(parsed.get("categoria", "otros")),
            impact=parsed.get("impacto", "desconocido"),
            urgency=parsed.get("urgencia", "desconocido"),
            calculated_priority=prioridad,
            summary=parsed.get("resumen", "Clasificado automáticamente por IA"),
            initial_response=parsed.get("respuesta_sugerida", ""),
            note="Clasificación automática — revisión humana disponible",
            is_valid=True,
        ))
        db.add(DecisionHistory(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action="auto_clasificado",
            field_changed="status",
            new_value="clasificado",
        ))

    elif action == "needs_info":
        ticket.status = "pendiente_informacion"
        # Save info request
        preguntas = cls_result.get("preguntas_solicitante") or []
        db.add(InfoRequest(
            ticket_id=ticket.id,
            preguntas=json.dumps(preguntas, ensure_ascii=False),
        ))
        db.add(DecisionHistory(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action="solicitud_informacion",
            field_changed="status",
            new_value="pendiente_informacion",
        ))

    elif action == "escalate_tecnico":
        ticket.status = "en_revision"
        db.add(DecisionHistory(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action="derivado_tecnico",
            field_changed="status",
            new_value="en_revision",
            reason=cls_result.get("motivo_escalamiento"),
        ))

    # manual_fallback: ticket stays "recibido", already set

    db.commit()
    db.refresh(ticket)

    return TicketCreateResponse(
        ticket=TicketOut.model_validate(ticket),
        classification=AutoClassificationResult(**cls_result),
    )


def _normalize_category(cat: str) -> str:
    """Map LLM category name to DB enum value."""
    mapping = {
        "Accesos y autenticación": "accesos_autenticacion",
        "Conectividad y redes": "conectividad_redes",
        "Hardware": "hardware",
        "Software y aplicaciones": "software_aplicaciones",
        "Sistemas corporativos": "sistemas_corporativos",
        "Correo electrónico": "correo_electronico",
        "Seguridad informática": "seguridad_informatica",
        "Impresión y periféricos": "impresion_perifericos",
        "Otros": "otros",
    }
    return mapping.get(cat, cat.lower().replace(" ", "_").replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u") if cat else "otros")


@router.get("", response_model=TicketListOut)
def list_tickets(
    ticket_status: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Ticket).options(joinedload(Ticket.author))
    if current_user.role == "solicitante":
        q = q.filter(Ticket.author_id == current_user.id)
    if ticket_status:
        q = q.filter(Ticket.status == ticket_status)
    if category:
        q = q.join(HumanDecision, HumanDecision.ticket_id == Ticket.id).filter(
            HumanDecision.category == category
        )
    total = q.count()
    items = q.order_by(Ticket.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return TicketListOut(
        items=[TicketOut.model_validate(t) for t in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).options(joinedload(Ticket.author)).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    _assert_ticket_access(ticket, current_user)
    return TicketOut.model_validate(ticket)


@router.post("/{ticket_id}/review", response_model=DecisionOut, status_code=201)
def classify_ticket(
    ticket_id: str,
    body: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ALLOWED_REVIEWER_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    if ticket.status == "clasificado":
        raise HTTPException(status_code=409, detail="Ticket ya clasificado. Use PUT para corregir.")

    priority = calculate_priority(body.impact.value, body.urgency.value)

    # Close any open pending decision
    for d in ticket.decisions:
        if not d.is_valid:
            d.is_valid = False

    decision = HumanDecision(
        ticket_id=ticket.id,
        reviewer_id=current_user.id,
        category=body.category.value,
        impact=body.impact.value,
        urgency=body.urgency.value,
        calculated_priority=priority,
        summary=body.summary,
        initial_response=body.initial_response,
        note=body.note,
        session_id=body.session_id,
        measured_start=body.measured_start,
        is_valid=True,
    )
    db.add(decision)

    if priority == "pendiente_informacion":
        ticket.status = "pendiente_informacion"
    else:
        ticket.status = "clasificado"

    db.add(DecisionHistory(
        ticket_id=ticket.id,
        actor_id=current_user.id,
        action="clasificado",
        field_changed="status",
        old_value=ticket.status,
        new_value=ticket.status,
    ))
    db.commit()
    db.refresh(decision)
    return DecisionOut.model_validate(decision)


@router.put("/{ticket_id}/review", response_model=DecisionOut)
def correct_classification(
    ticket_id: str,
    body: ReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ALLOWED_REVIEWER_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")

    decision = (
        db.query(HumanDecision)
        .filter(HumanDecision.ticket_id == ticket_id, HumanDecision.is_valid == True)
        .order_by(HumanDecision.created_at.desc())
        .first()
    )
    if not decision:
        raise HTTPException(status_code=404, detail="No hay clasificación vigente para corregir")

    changes = []
    if body.category is not None and body.category.value != decision.category:
        changes.append(("category", decision.category, body.category.value))
        decision.category = body.category.value
    if body.impact is not None and body.impact.value != decision.impact:
        changes.append(("impact", decision.impact, body.impact.value))
        decision.impact = body.impact.value
    if body.urgency is not None and body.urgency.value != decision.urgency:
        changes.append(("urgency", decision.urgency, body.urgency.value))
        decision.urgency = body.urgency.value
    if body.summary is not None:
        changes.append(("summary", decision.summary, body.summary.strip()))
        decision.summary = body.summary.strip()
    if body.initial_response is not None:
        changes.append(("initial_response", decision.initial_response, body.initial_response.strip()))
        decision.initial_response = body.initial_response.strip()
    if body.note is not None:
        decision.note = body.note

    new_priority = calculate_priority(decision.impact, decision.urgency)
    if new_priority != decision.calculated_priority:
        changes.append(("calculated_priority", decision.calculated_priority, new_priority))
        decision.calculated_priority = new_priority

    if new_priority == "pendiente_informacion":
        ticket.status = "pendiente_informacion"
    else:
        ticket.status = "clasificado"

    for field, old, new in changes:
        db.add(DecisionHistory(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action="corregido",
            field_changed=field,
            old_value=str(old),
            new_value=str(new),
            reason=body.reason,
        ))

    db.commit()
    db.refresh(decision)
    return DecisionOut.model_validate(decision)


@router.get("/{ticket_id}/classification-result", response_model=ClassificationResultOut)
def get_classification_result(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    _assert_ticket_access(ticket, current_user)

    latest_analysis = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.ticket_id == ticket_id)
        .order_by(AIAnalysis.created_at.desc())
        .first()
    )

    latest_decision = (
        db.query(HumanDecision)
        .filter(HumanDecision.ticket_id == ticket_id, HumanDecision.is_valid == True)
        .order_by(HumanDecision.created_at.desc())
        .first()
    )

    info_reqs = (
        db.query(InfoRequest)
        .filter(InfoRequest.ticket_id == ticket_id)
        .order_by(InfoRequest.created_at.desc())
        .all()
    )

    return ClassificationResultOut(
        ticket_id=ticket_id,
        action=ticket.auto_classification_action,
        auto_decision={"category": latest_decision.category, "priority": latest_decision.calculated_priority} if latest_decision and ticket.is_auto_classified else None,
        ai_analysis=AIAnalysisOut.model_validate(latest_analysis) if latest_analysis else None,
        info_requests=[InfoRequestOut.from_model(r) for r in info_reqs],
        can_be_corrected_by_tecnico=True,
        prioridad_calculada=latest_decision.calculated_priority if latest_decision else None,
        llm_mode=latest_analysis.model_id if latest_analysis else None,
    )


MAX_REANALYSIS = 2


@router.post("/{ticket_id}/add-info", response_model=TicketCreateResponse, status_code=201)
def add_info(
    ticket_id: str,
    body: AddInfoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from ..auto_classifier import classify_ticket_auto

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    _assert_ticket_access(ticket, current_user)

    if ticket.status not in ("pendiente_informacion", "recibido"):
        raise HTTPException(status_code=409, detail="Solo se puede añadir información a tickets pendientes")

    if int(ticket.reanalysis_count or 0) >= MAX_REANALYSIS:
        raise HTTPException(status_code=409, detail=f"Límite de {MAX_REANALYSIS} re-análisis alcanzado. Un técnico revisará el ticket.")

    # Mark any open info request as answered
    open_reqs = db.query(InfoRequest).filter(
        InfoRequest.ticket_id == ticket_id,
        InfoRequest.answered_at == None,
    ).all()
    for req in open_reqs:
        req.respuesta_solicitante = body.informacion_adicional
        req.answered_at = datetime.now(timezone.utc)

    # Append info to description
    ticket.description = f"{ticket.description}\n\n[Información adicional del solicitante]: {body.informacion_adicional}"
    ticket.reanalysis_count = (ticket.reanalysis_count or 0) + 1

    db.add(DecisionHistory(
        ticket_id=ticket.id,
        actor_id=current_user.id,
        action="informacion_adicional",
        field_changed="description",
        new_value=body.informacion_adicional[:500],
    ))
    db.flush()

    # Re-run classification
    cls_result = classify_ticket_auto(ticket.title, ticket.description)
    action = cls_result["action"]

    parsed = cls_result.get("suggestion") or {}
    llm_m = cls_result["llm_metrics"]
    analysis = AIAnalysis(
        ticket_id=ticket.id,
        model_id=cls_result["llm_mode"],
        prompt_version="auto_v1_reanalysis",
        raw_response=json.dumps(parsed, ensure_ascii=False) if parsed else None,
        parsed_categoria=parsed.get("categoria"),
        parsed_impacto=parsed.get("impacto"),
        parsed_urgencia=parsed.get("urgencia"),
        parsed_resumen=parsed.get("resumen"),
        parsed_respuesta=parsed.get("respuesta_sugerida"),
        parsed_confianza=parsed.get("confianza"),
        parsed_requiere_revision=True,
        parsed_informacion_insuficiente=parsed.get("informacion_insuficiente", False),
        parsed_datos_faltantes=parsed.get("datos_faltantes"),
        is_valid_json=parsed != {},
        latency_ms=llm_m.get("latency_ms"),
        tokens_input=llm_m.get("tokens_in"),
        tokens_output=llm_m.get("tokens_out"),
        cost_clp_estimate=llm_m.get("cost_clp"),
        attempts=1.0,
    )
    db.add(analysis)

    ticket.is_auto_classified = (action == "auto_classified")
    ticket.auto_classification_action = action

    if action == "auto_classified":
        ticket.status = "clasificado"
        prioridad = cls_result["prioridad_calculada"]
        db.add(HumanDecision(
            ticket_id=ticket.id,
            reviewer_id=current_user.id,
            category=_normalize_category(parsed.get("categoria", "otros")),
            impact=parsed.get("impacto", "desconocido"),
            urgency=parsed.get("urgencia", "desconocido"),
            calculated_priority=prioridad,
            summary=parsed.get("resumen", "Clasificado automáticamente tras información adicional"),
            initial_response=parsed.get("respuesta_sugerida", ""),
            note="Re-clasificación automática tras información adicional del solicitante",
            is_valid=True,
        ))
    elif action == "needs_info":
        ticket.status = "pendiente_informacion"
        preguntas = cls_result.get("preguntas_solicitante") or []
        db.add(InfoRequest(
            ticket_id=ticket.id,
            preguntas=json.dumps(preguntas, ensure_ascii=False),
        ))
    elif action == "escalate_tecnico":
        ticket.status = "en_revision"
    # manual_fallback: stays pending

    db.commit()
    db.refresh(ticket)

    return TicketCreateResponse(
        ticket=TicketOut.model_validate(ticket),
        classification=AutoClassificationResult(**cls_result),
    )


@router.get("/{ticket_id}/history", response_model=list[HistoryEntryOut])
def get_history(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*HISTORY_VIEWER_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    entries = (
        db.query(DecisionHistory)
        .filter(DecisionHistory.ticket_id == ticket_id)
        .order_by(DecisionHistory.timestamp.asc())
        .all()
    )
    return [HistoryEntryOut.model_validate(e) for e in entries]


@router.post("/{ticket_id}/start-classification", response_model=DecisionOut, status_code=201)
def start_classification(
    ticket_id: str,
    body: StartClassificationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ALLOWED_REVIEWER_ROLES)),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")

    # Mark as in review
    if ticket.status == "recibido":
        ticket.status = "en_revision"

    start_time = body.measured_start or datetime.now(timezone.utc)
    # Create a draft decision to record start time
    decision = HumanDecision(
        ticket_id=ticket.id,
        reviewer_id=current_user.id,
        category="otros",  # placeholder, will be updated on finish
        impact="desconocido",
        urgency="desconocido",
        calculated_priority="pendiente_informacion",
        summary="",
        initial_response="",
        session_id=body.session_id,
        measured_start=start_time,
        is_valid=False,
    )
    db.add(decision)
    db.add(DecisionHistory(
        ticket_id=ticket.id,
        actor_id=current_user.id,
        action="inicio_clasificacion",
        field_changed="measured_start",
        new_value=start_time.isoformat(),
    ))
    db.commit()
    db.refresh(decision)
    return DecisionOut.model_validate(decision)


@router.post("/{ticket_id}/finish-classification", response_model=DecisionOut)
def finish_classification(
    ticket_id: str,
    body: FinishClassificationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ALLOWED_REVIEWER_ROLES)),
):
    decision = (
        db.query(HumanDecision)
        .filter(
            HumanDecision.ticket_id == ticket_id,
            HumanDecision.is_valid == True,
        )
        .order_by(HumanDecision.created_at.desc())
        .first()
    )
    if not decision:
        raise HTTPException(status_code=404, detail="No hay clasificación válida para cerrar")

    end_time = body.measured_end or datetime.now(timezone.utc)
    decision.measured_end = end_time

    if decision.measured_start:
        delta = (end_time - decision.measured_start).total_seconds()
        if delta >= 0:
            decision.duration_seconds = delta

    db.commit()
    db.refresh(decision)
    return DecisionOut.model_validate(decision)
