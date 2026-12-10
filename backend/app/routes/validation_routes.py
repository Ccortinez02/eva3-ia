"""
Dataset validation routes — allow supervisors/admins to approve/correct
reference labels before freezing the dataset for formal evaluation.
Reference labels must NOT be shown to the LLM or during evaluation.
"""
import json
import hashlib
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import DatasetValidation, DatasetFreeze, User
from ..schemas import UserRole

router = APIRouter(prefix="/api/validation", tags=["validation"])

DATASETS_DIR = Path(__file__).parent.parent.parent.parent / "datasets"


def _load_eval_tickets() -> list[dict]:
    path = DATASETS_DIR / "evaluacion_50.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _compute_dataset_hash() -> str:
    path = DATASETS_DIR / "evaluacion_50.json"
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- Schemas ---

class ValidationSubmit(BaseModel):
    approved_categoria: str
    approved_impacto: str
    approved_urgencia: str
    approved_prioridad: str
    approved_by: str  # reviewer display name
    observations: Optional[str] = None
    status: str = "aprobado"  # "aprobado" | "desacuerdo" | "corregido"


class FreezeRequest(BaseModel):
    frozen_by: str


# --- Endpoints ---

@router.get("/tickets")
def list_validation_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """List all 50 evaluation tickets with their current validation status."""
    tickets = _load_eval_tickets()
    result = []
    for t in tickets:
        val = db.query(DatasetValidation).filter(
            DatasetValidation.ticket_ref_id == t["id"],
            DatasetValidation.dataset_type == "evaluacion",
        ).first()
        result.append({
            "id": t["id"],
            "titulo": t.get("titulo", ""),
            "descripcion": t.get("descripcion", ""),
            "tipo": t.get("tipo", ""),
            "original_categoria": t.get("etiqueta_categoria", ""),
            "original_impacto": t.get("etiqueta_impacto", ""),
            "original_urgencia": t.get("etiqueta_urgencia", ""),
            "original_prioridad": t.get("etiqueta_prioridad", ""),
            "validation_status": val.status if val else "pendiente",
            "approved_by": val.approved_by if val else None,
            "approved_categoria": val.approved_categoria if val else None,
            "approved_impacto": val.approved_impacto if val else None,
            "approved_urgencia": val.approved_urgencia if val else None,
            "approved_prioridad": val.approved_prioridad if val else None,
            "observations": val.observations if val else None,
        })
    return result


@router.get("/tickets/{ticket_id}")
def get_validation_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Get one ticket for validation — NO LLM predictions shown."""
    tickets = _load_eval_tickets()
    t = next((x for x in tickets if x["id"] == ticket_id), None)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket de referencia no encontrado")

    val = db.query(DatasetValidation).filter(
        DatasetValidation.ticket_ref_id == ticket_id,
        DatasetValidation.dataset_type == "evaluacion",
    ).first()

    return {
        "id": t["id"],
        "titulo": t.get("titulo", ""),
        "descripcion": t.get("descripcion", ""),
        "tipo": t.get("tipo", ""),
        "notas": t.get("notas", ""),
        "original_categoria": t.get("etiqueta_categoria", ""),
        "original_impacto": t.get("etiqueta_impacto", ""),
        "original_urgencia": t.get("etiqueta_urgencia", ""),
        "original_prioridad": t.get("etiqueta_prioridad", ""),
        "validation": {
            "status": val.status if val else "pendiente",
            "approved_by": val.approved_by if val else None,
            "approved_categoria": val.approved_categoria if val else t.get("etiqueta_categoria"),
            "approved_impacto": val.approved_impacto if val else t.get("etiqueta_impacto"),
            "approved_urgencia": val.approved_urgencia if val else t.get("etiqueta_urgencia"),
            "approved_prioridad": val.approved_prioridad if val else t.get("etiqueta_prioridad"),
            "observations": val.observations if val else None,
        } if val else None,
        # Explicitly NOT including any LLM predictions
    }


@router.post("/tickets/{ticket_id}")
def submit_validation(
    ticket_id: str,
    body: ValidationSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Approve or correct the reference labels for one evaluation ticket."""
    tickets = _load_eval_tickets()
    t = next((x for x in tickets if x["id"] == ticket_id), None)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket de referencia no encontrado")

    # Check dataset not frozen
    freeze = db.query(DatasetFreeze).filter(DatasetFreeze.dataset_type == "evaluacion").first()
    if freeze:
        raise HTTPException(
            status_code=409,
            detail=f"Dataset congelado el {freeze.frozen_at.isoformat()} por {freeze.frozen_by}. No se pueden modificar etiquetas.",
        )

    valid_statuses = {"aprobado", "desacuerdo", "corregido"}
    if body.status not in valid_statuses:
        raise HTTPException(status_code=422, detail=f"status debe ser uno de: {valid_statuses}")

    val = db.query(DatasetValidation).filter(
        DatasetValidation.ticket_ref_id == ticket_id,
        DatasetValidation.dataset_type == "evaluacion",
    ).first()

    reviewer_email = current_user.email
    reviewer_name = body.approved_by or current_user.full_name

    if val is None:
        # First reviewer
        val = DatasetValidation(
            ticket_ref_id=ticket_id,
            dataset_type="evaluacion",
            original_categoria=t.get("etiqueta_categoria", ""),
            original_impacto=t.get("etiqueta_impacto", ""),
            original_urgencia=t.get("etiqueta_urgencia", ""),
            original_prioridad=t.get("etiqueta_prioridad", ""),
            approved_categoria=body.approved_categoria,
            approved_impacto=body.approved_impacto,
            approved_urgencia=body.approved_urgencia,
            approved_prioridad=body.approved_prioridad,
            approved_by=reviewer_name,
            approved_by_email=reviewer_email,
            observations=body.observations,
            status="revisado_por_uno",
        )
        db.add(val)
    elif val.approved_by_email == reviewer_email:
        # Same reviewer updating their own review (before second reviewer)
        val.approved_categoria = body.approved_categoria
        val.approved_impacto = body.approved_impacto
        val.approved_urgencia = body.approved_urgencia
        val.approved_prioridad = body.approved_prioridad
        val.approved_by = reviewer_name
        val.observations = body.observations
        val.updated_at = datetime.now(timezone.utc)
    else:
        # Second reviewer — compare with first
        val.second_reviewer_email = reviewer_email
        val.second_reviewer_name = reviewer_name
        val.second_reviewer_categoria = body.approved_categoria
        val.second_reviewer_impacto = body.approved_impacto
        val.second_reviewer_urgencia = body.approved_urgencia
        val.second_reviewer_prioridad = body.approved_prioridad
        val.second_reviewer_observations = body.observations
        val.second_reviewer_verdict = body.status

        # Determine consensus
        same = (
            val.approved_categoria == body.approved_categoria
            and val.approved_impacto == body.approved_impacto
            and val.approved_urgencia == body.approved_urgencia
            and val.approved_prioridad == body.approved_prioridad
        )
        val.status = "consensuado" if same else "desacuerdo"
        val.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(val)
    return {"ok": True, "ticket_id": ticket_id, "status": val.status}


@router.get("/progress")
def get_validation_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Return validation progress summary."""
    tickets = _load_eval_tickets()
    total = len(tickets)
    vals = db.query(DatasetValidation).filter(DatasetValidation.dataset_type == "evaluacion").all()
    by_status = {"aprobado": 0, "desacuerdo": 0, "corregido": 0, "pendiente": 0}
    for v in vals:
        by_status[v.status] = by_status.get(v.status, 0) + 1
    aprobados = by_status["aprobado"] + by_status["corregido"]
    pendientes = total - len(vals)
    by_status["pendiente"] = pendientes

    freeze = db.query(DatasetFreeze).filter(DatasetFreeze.dataset_type == "evaluacion").first()

    return {
        "total": total,
        "aprobados": aprobados,
        "pendientes": pendientes,
        "desacuerdos": by_status["desacuerdo"],
        "by_status": by_status,
        "frozen": freeze is not None,
        "frozen_at": freeze.frozen_at.isoformat() if freeze else None,
        "frozen_by": freeze.frozen_by if freeze else None,
        "ready_to_freeze": aprobados == total,
    }


@router.get("/dataset-frozen")
def get_freeze_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    freeze = db.query(DatasetFreeze).filter(DatasetFreeze.dataset_type == "evaluacion").first()
    return {
        "frozen": freeze is not None,
        "frozen_at": freeze.frozen_at.isoformat() if freeze else None,
        "frozen_by": freeze.frozen_by if freeze else None,
        "ticket_count": int(freeze.ticket_count) if freeze else 0,
    }


@router.post("/freeze")
def freeze_dataset(
    body: FreezeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Freeze the evaluation dataset — only allowed when all 50 tickets are approved."""
    tickets = _load_eval_tickets()
    total = len(tickets)

    existing = db.query(DatasetFreeze).filter(DatasetFreeze.dataset_type == "evaluacion").first()
    if existing:
        raise HTTPException(status_code=409, detail="Dataset ya está congelado.")

    vals = db.query(DatasetValidation).filter(
        DatasetValidation.dataset_type == "evaluacion",
        DatasetValidation.status.in_(["aprobado", "corregido", "consensuado"]),
    ).count()

    if vals < total:
        raise HTTPException(
            status_code=409,
            detail=f"Solo {vals}/{total} tickets aprobados/consensuados. Todos deben estar validados antes de congelar.",
        )

    # Hash covers both the dataset file and the approved labels
    import hashlib as _hl
    all_vals = db.query(DatasetValidation).filter(DatasetValidation.dataset_type == "evaluacion").all()
    combined = _compute_dataset_hash()
    labels_str = json.dumps(
        sorted([
            {"id": v.ticket_ref_id, "cat": v.approved_categoria, "imp": v.approved_impacto,
             "urg": v.approved_urgencia, "pri": v.approved_prioridad}
            for v in all_vals
        ], key=lambda x: x["id"]),
        ensure_ascii=False, sort_keys=True
    )
    combined_hash = _hl.sha256((combined + labels_str).encode()).hexdigest()

    freeze = DatasetFreeze(
        dataset_type="evaluacion",
        frozen_by=body.frozen_by,
        ticket_count=float(total),
        hash_sha256=combined_hash,
    )
    db.add(freeze)
    db.commit()
    return {"ok": True, "frozen_at": freeze.frozen_at.isoformat(), "frozen_by": freeze.frozen_by, "ticket_count": total}


@router.get("/audit-recommendations")
def get_audit_recommendations(
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Return AI audit recommendations from evaluacion_50_revisado.json if available."""
    revised_path = DATASETS_DIR / "evaluacion_50_revisado.json"
    if not revised_path.exists():
        return {"available": False, "message": "No hay auditoría disponible. Ejecute la auditoría primero."}

    revised = json.loads(revised_path.read_text(encoding="utf-8"))

    from collections import Counter
    estado_counts = Counter(r["estado_revision"] for r in revised)

    tickets_summary = []
    for r in revised:
        tickets_summary.append({
            "id": r["id"],
            "titulo": r.get("titulo", "")[:80],
            "estado": r["estado_revision"],
            "es_ambiguo": r.get("es_ambiguo", False),
            "informacion_insuficiente": r.get("informacion_insuficiente", False),
            "requiere_revision_humana": r.get("requiere_revision_humana", False),
            "etiquetas_originales": r.get("etiquetas_originales", {}),
            "propuesta": r.get("propuesta_consenso", {}),
            "discrepancias": r.get("discrepancias", {}),
            "justificacion_categoria": (r.get("revisor_a", {}) or {}).get("justificacion_categoria", ""),
            "categoria_alternativa": (r.get("revisor_a", {}) or {}).get("categoria_alternativa"),
        })

    return {
        "available": True,
        "version_revision": "1.2",
        "fecha_revision": "2026-12-09",
        "revisor_modelo": "claude-sonnet-4-6",
        "advertencia": "Revisión IA — NO aprobada por humanos. Requiere validación de Cristopher y Benjamin.",
        "total": len(revised),
        "consistentes": estado_counts.get("CONSISTENTE", 0),
        "correcciones_propuestas": estado_counts.get("CORRECCION_PROPUESTA", 0),
        "ambiguos": estado_counts.get("AMBIGUO", 0),
        "info_insuficiente": estado_counts.get("INFORMACION_INSUFICIENTE", 0),
        "requieren_revision_humana": estado_counts.get("REQUIERE_REVISION_HUMANA", 0),
        "tickets": tickets_summary,
    }
