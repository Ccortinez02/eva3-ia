import json
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..models import Ticket, HumanDecision, AIAnalysis, DecisionHistory
from ..auth import require_role
from ..schemas import MetricsExtendedOut, TimingStats, OperationalMetricsOut, AutoEvalSummaryOut

router = APIRouter(prefix="/api", tags=["metrics"])

METRICS_ROLES = ("supervisor", "administrador", "tecnico")

RESULTS_DIR = Path(__file__).resolve().parents[3] / "results" / "auto_eval"


@router.get("/metrics", response_model=MetricsExtendedOut)
def get_metrics(
    db: Session = Depends(get_db),
    _: object = Depends(require_role(*METRICS_ROLES)),
):
    total = db.query(Ticket).count()

    by_status_rows = db.query(Ticket.status, func.count()).group_by(Ticket.status).all()
    by_status = {r[0]: r[1] for r in by_status_rows}

    by_category_rows = (
        db.query(HumanDecision.category, func.count())
        .filter(HumanDecision.is_valid == True)
        .group_by(HumanDecision.category)
        .all()
    )
    by_category = {r[0]: r[1] for r in by_category_rows}

    by_priority_rows = (
        db.query(HumanDecision.calculated_priority, func.count())
        .filter(HumanDecision.is_valid == True)
        .group_by(HumanDecision.calculated_priority)
        .all()
    )
    by_priority = {r[0]: r[1] for r in by_priority_rows}

    durations = (
        db.query(HumanDecision.duration_seconds)
        .filter(HumanDecision.is_valid == True, HumanDecision.duration_seconds != None)
        .all()
    )
    duration_values = [r[0] for r in durations if r[0] is not None and r[0] >= 0]
    count = len(duration_values)

    if count > 0:
        mean_val = sum(duration_values) / count
        min_val = min(duration_values)
        max_val = max(duration_values)
    else:
        mean_val = min_val = max_val = None

    note = (
        f"{count} medición(es) válida(s) con duración registrada."
        if count > 0
        else "Sin mediciones válidas registradas aún. Evaluación formal pendiente (sprints 3/4)."
    )

    # Operational metrics: auto classification breakdown
    total_t = total or 1
    action_counts: dict[str, int] = {}
    for action in ("auto_classified", "needs_info", "escalate_tecnico", "manual_fallback"):
        c = db.query(Ticket).filter(Ticket.auto_classification_action == action).count()
        action_counts[action] = c

    corrected = (
        db.query(DecisionHistory)
        .filter(DecisionHistory.action == "corregido")
        .join(Ticket, Ticket.id == DecisionHistory.ticket_id)
        .filter(Ticket.is_auto_classified == True)
        .count()
    )

    auto_latencies = (
        db.query(AIAnalysis.latency_ms)
        .join(Ticket, Ticket.id == AIAnalysis.ticket_id)
        .filter(Ticket.auto_classification_action == "auto_classified", AIAnalysis.latency_ms != None)
        .all()
    )
    lat_values = [r[0] for r in auto_latencies if r[0] is not None]
    avg_lat = sum(lat_values) / len(lat_values) if lat_values else None

    operational = OperationalMetricsOut(
        auto_classified={"count": action_counts["auto_classified"], "pct": round(action_counts["auto_classified"] / total_t, 4)},
        needs_info={"count": action_counts["needs_info"], "pct": round(action_counts["needs_info"] / total_t, 4)},
        escalated_tecnico={"count": action_counts["escalate_tecnico"], "pct": round(action_counts["escalate_tecnico"] / total_t, 4)},
        manual_fallback={"count": action_counts["manual_fallback"], "pct": round(action_counts["manual_fallback"] / total_t, 4)},
        corrected_after_auto={"count": corrected, "pct": round(corrected / max(action_counts["auto_classified"], 1), 4)},
        avg_auto_latency_ms=avg_lat,
    )

    # Auto evaluation summary from last result file
    auto_eval_summary = _load_last_eval_summary()

    return MetricsExtendedOut(
        total_tickets=total,
        by_status=by_status,
        by_category=by_category,
        by_priority=by_priority,
        timing_stats=TimingStats(count=count, mean=mean_val, min=min_val, max=max_val, sample_size_note=note),
        operational=operational,
        auto_evaluation=auto_eval_summary,
    )


def _load_last_eval_summary() -> AutoEvalSummaryOut:
    if not RESULTS_DIR.exists():
        return AutoEvalSummaryOut()
    files = sorted(RESULTS_DIR.glob("eval_summary_*.json"), reverse=True)
    if not files:
        return AutoEvalSummaryOut()
    try:
        data = json.loads(files[0].read_text(encoding="utf-8"))
        cat = data.get("accuracy_categoria") or {}
        pri = data.get("accuracy_prioridad") or {}
        jv = data.get("json_validos") or {}
        return AutoEvalSummaryOut(
            last_run=data.get("timestamp"),
            accuracy_categoria=cat,
            accuracy_prioridad=pri,
            json_validos_pct=jv.get("value"),
            latencia_media_ms=data.get("latencia_media_ms"),
            costo_total_clp=data.get("costo_total_clp"),
        )
    except Exception:
        return AutoEvalSummaryOut()


@router.get("/health")
def health():
    from ..config import settings
    has_llm = bool(settings.gemini_api_key.strip())
    return {
        "status": "ok",
        "version": "1.2.0-sprint4",
        "mode": "manual+ai" if has_llm else "manual",
        "llm_configured": has_llm,
    }
