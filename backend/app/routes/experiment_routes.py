"""
Experiment management routes — assignment, progress tracking, and seeding.
"""
import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import ExperimentAssignment, EvaluationSession, DatasetValidation, DatasetFreeze, User

router = APIRouter(prefix="/api/experiment", tags=["experiment"])

DATASETS_DIR = Path(__file__).parent.parent.parent.parent / "datasets"
ASSIGNMENT_FILE = DATASETS_DIR / "asignacion_experimental.json"


def _load_assignment() -> dict:
    if not ASSIGNMENT_FILE.exists():
        return {}
    return json.loads(ASSIGNMENT_FILE.read_text(encoding="utf-8"))


def _is_cristopher(name: str) -> bool:
    return "cristopher" in name.lower()


def _is_benjamin(name: str) -> bool:
    return "benjamin" in name.lower()


@router.get("/assignment")
def get_assignment(
    current_user: User = Depends(get_current_user),
):
    """Return the experimental assignment (groups A/B and scenarios per evaluator)."""
    data = _load_assignment()
    if not data:
        raise HTTPException(status_code=404, detail="Archivo asignacion_experimental.json no encontrado")
    return data


@router.post("/seed-assignments")
def seed_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Load asignacion_experimental.json into ExperimentAssignment table (idempotent)."""
    data = _load_assignment()
    if not data:
        raise HTTPException(status_code=404, detail="Archivo asignacion_experimental.json no encontrado")

    version = data.get("version", "1.0")
    grupo_a = data.get("grupo_a", {})
    grupo_b = data.get("grupo_b", {})

    created = 0
    skipped = 0
    for ticket_id in grupo_a.get("ticket_ids", []):
        exists = db.query(ExperimentAssignment).filter(
            ExperimentAssignment.ticket_ref_id == ticket_id,
            ExperimentAssignment.assignment_version == version,
        ).first()
        if not exists:
            db.add(ExperimentAssignment(
                ticket_ref_id=ticket_id,
                grupo="A",
                cristopher_scenario=grupo_a.get("cristopher", "manual"),
                benjamin_scenario=grupo_a.get("benjamin", "asistido"),
                assignment_version=version,
            ))
            created += 1
        else:
            skipped += 1

    for ticket_id in grupo_b.get("ticket_ids", []):
        exists = db.query(ExperimentAssignment).filter(
            ExperimentAssignment.ticket_ref_id == ticket_id,
            ExperimentAssignment.assignment_version == version,
        ).first()
        if not exists:
            db.add(ExperimentAssignment(
                ticket_ref_id=ticket_id,
                grupo="B",
                cristopher_scenario=grupo_b.get("cristopher", "asistido"),
                benjamin_scenario=grupo_b.get("benjamin", "manual"),
                assignment_version=version,
            ))
            created += 1
        else:
            skipped += 1

    db.commit()
    return {"ok": True, "created": created, "skipped": skipped, "version": version}


@router.get("/my-tickets")
def get_my_tickets(
    scenario: Optional[str] = None,  # "manual" or "asistido"
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("tecnico", "supervisor", "administrador")),
):
    """Return tickets assigned to the current user, filtered by scenario."""
    name = current_user.full_name.lower()
    assignments = db.query(ExperimentAssignment).all()

    result = []
    for a in assignments:
        if _is_cristopher(name):
            user_scenario = a.cristopher_scenario
        elif _is_benjamin(name):
            user_scenario = a.benjamin_scenario
        else:
            # Other users see all tickets (for testing purposes)
            user_scenario = "manual" if a.grupo == "A" else "asistido"

        if scenario and user_scenario != scenario:
            continue

        # Check if already completed
        done = db.query(EvaluationSession).filter(
            EvaluationSession.ticket_ref_id == a.ticket_ref_id,
            EvaluationSession.evaluator_email == current_user.email,
            EvaluationSession.scenario == ("A" if user_scenario == "manual" else "B"),
            EvaluationSession.is_valid == True,
            EvaluationSession.is_aborted == False,
        ).first()

        result.append({
            "ticket_ref_id": a.ticket_ref_id,
            "grupo": a.grupo,
            "scenario": user_scenario,
            "eval_scenario_code": "A" if user_scenario == "manual" else "B",
            "completed": done is not None,
            "session_id": done.session_id if done else None,
        })

    return {"tickets": result, "total": len(result)}


@router.get("/progress")
def get_experiment_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "administrador")),
):
    """Return full experimental progress from real DB data."""
    # Validation progress
    vals = db.query(DatasetValidation).filter(DatasetValidation.dataset_type == "evaluacion").all()
    cristopher_revisados = sum(
        1 for v in vals
        if v.approved_by and _is_cristopher(v.approved_by)
        or v.second_reviewer_name and _is_cristopher(v.second_reviewer_name)
    )
    benjamin_revisados = sum(
        1 for v in vals
        if v.approved_by and _is_benjamin(v.approved_by)
        or v.second_reviewer_name and _is_benjamin(v.second_reviewer_name)
    )
    consensuados = sum(1 for v in vals if v.status in ("consensuado", "aprobado", "corregido"))
    freeze = db.query(DatasetFreeze).filter(DatasetFreeze.dataset_type == "evaluacion").first()

    # Evaluation session counts (valid, non-aborted)
    def _count(evaluator_check, scenario_code: str) -> int:
        sessions = db.query(EvaluationSession).filter(
            EvaluationSession.scenario == scenario_code,
            EvaluationSession.is_valid == True,
            EvaluationSession.is_aborted == False,
        ).all()
        return sum(1 for s in sessions if evaluator_check(s.evaluator_name or ""))

    c_manual = _count(_is_cristopher, "A")
    c_asistido = _count(_is_cristopher, "B")
    b_manual = _count(_is_benjamin, "A")
    b_asistido = _count(_is_benjamin, "B")

    total_manual = db.query(EvaluationSession).filter(
        EvaluationSession.scenario == "A",
        EvaluationSession.is_valid == True,
        EvaluationSession.is_aborted == False,
    ).count()
    total_asistido = db.query(EvaluationSession).filter(
        EvaluationSession.scenario == "B",
        EvaluationSession.is_valid == True,
        EvaluationSession.is_aborted == False,
    ).count()

    return {
        "validation": {
            "cristopher_revisados": cristopher_revisados,
            "benjamin_revisados": benjamin_revisados,
            "consensuados": consensuados,
            "total": 50,
            "dataset_frozen": freeze is not None,
            "frozen_at": freeze.frozen_at.isoformat() if freeze else None,
        },
        "evaluaciones": {
            "cristopher_manuales": {"completadas": c_manual, "total": 25},
            "cristopher_asistidas": {"completadas": c_asistido, "total": 25},
            "benjamin_manuales": {"completadas": b_manual, "total": 25},
            "benjamin_asistidas": {"completadas": b_asistido, "total": 25},
            "total_manuales": {"completadas": total_manual, "total": 50},
            "total_asistidas": {"completadas": total_asistido, "total": 50},
            "total_mediciones": {"completadas": total_manual + total_asistido, "total": 100},
        },
        "evaluation_complete": (total_manual + total_asistido) >= 100,
        "note": "Conteos desde DB real. Cristopher/Benjamin identificados por full_name.",
    }
