"""
Endpoints de resultados de evaluación A/B.

GET  /api/results                  — lista archivos de resultados disponibles
GET  /api/results/{filename}       — devuelve un resultado específico
GET  /api/results/compare          — compara escenario A vs B (últimos o por nombre)
GET  /api/results/export/csv       — exporta comparación como CSV
GET  /api/results/export/json      — exporta comparación como JSON (alias de /compare)
"""

from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from ..auth import require_role

router = APIRouter(prefix="/api/results", tags=["results"])

RESULTS_DIR = Path(__file__).resolve().parents[3] / "results"
AUTO_EVAL_DIR = RESULTS_DIR / "auto_eval"
ALLOWED_ROLES = ("tecnico", "supervisor", "administrador")
EVAL_ROLES = ("supervisor", "administrador")


def _get_results_dir() -> Path:
    return RESULTS_DIR


def _list_scenario_files(scenario: str) -> list[Path]:
    d = _get_results_dir()
    if not d.exists():
        return []
    files = sorted(d.glob(f"scenario_{scenario}_*.json"), reverse=True)
    return files


def _load_result(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@router.post("/run-auto-evaluation")
def run_auto_evaluation_endpoint(
    dry_run: bool = Query(False, description="Si True, usa mock LLM (no consume cuota)"),
    _: object = Depends(require_role(*EVAL_ROLES)),
):
    """
    Ejecuta la evaluación automatizada de los 50 tickets contra Gemini.
    Solo admin/supervisor. Resultados guardados en results/auto_eval/.
    NOTA: Las etiquetas de referencia son revisadas por IA, no validadas por humanos.
    """
    try:
        import sys
        backend_dir = Path(__file__).resolve().parents[2]
        if str(backend_dir) not in sys.path:
            sys.path.insert(0, str(backend_dir))
        from evaluation.auto_eval import run_auto_evaluation
        summary = run_auto_evaluation(AUTO_EVAL_DIR, dry_run=dry_run)
        return {"status": "ok", "summary": summary}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en evaluación: {type(e).__name__}: {e}")


@router.get("")
def list_results(
    _: object = Depends(require_role(*ALLOWED_ROLES)),
):
    """Lista todos los archivos de resultados disponibles."""
    d = _get_results_dir()
    if not d.exists():
        return {"results": [], "count": 0}

    files = sorted(d.glob("scenario_*.json"), reverse=True)
    items = []
    for f in files:
        stat = f.stat()
        items.append({
            "filename": f.name,
            "scenario": f.name[9],  # 'A' or 'B' after 'scenario_'
            "size_bytes": stat.st_size,
            "modified_at": stat.st_mtime,
        })
    return {"results": items, "count": len(items)}


@router.get("/compare")
def compare_scenarios(
    file_a: Optional[str] = Query(None, description="Nombre archivo escenario A"),
    file_b: Optional[str] = Query(None, description="Nombre archivo escenario B"),
    _: object = Depends(require_role(*ALLOWED_ROLES)),
):
    """
    Compara Escenario A (manual) vs Escenario B (LLM).
    Si no se especifican nombres, usa los más recientes de cada escenario.
    """
    if file_a:
        path_a = _get_results_dir() / file_a
        if not path_a.exists():
            raise HTTPException(404, f"Archivo no encontrado: {file_a}")
    else:
        candidates = _list_scenario_files("A")
        if not candidates:
            raise HTTPException(404, "No hay resultados del Escenario A. Ejecutar run_evaluation.py --scenario A")
        path_a = candidates[0]

    if file_b:
        path_b = _get_results_dir() / file_b
        if not path_b.exists():
            raise HTTPException(404, f"Archivo no encontrado: {file_b}")
    else:
        candidates = _list_scenario_files("B")
        if not candidates:
            raise HTTPException(404, "No hay resultados del Escenario B. Ejecutar run_evaluation.py --scenario B")
        path_b = candidates[0]

    data_a = _load_result(path_a)
    data_b = _load_result(path_b)

    return _build_comparison(data_a, data_b, str(path_a.name), str(path_b.name))


@router.get("/export/csv")
def export_csv(
    file_a: Optional[str] = Query(None),
    file_b: Optional[str] = Query(None),
    _: object = Depends(require_role(*ALLOWED_ROLES)),
):
    """Exporta la comparación A/B como CSV."""
    comparison = compare_scenarios(file_a=file_a, file_b=file_b, _=None)
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Métrica", "Escenario A (Manual)", "Escenario B (LLM)", "Delta (B-A)"])

    rows = comparison.get("comparison_rows", [])
    for row in rows:
        writer.writerow([
            row.get("metric"),
            row.get("scenario_a"),
            row.get("scenario_b"),
            row.get("delta"),
        ])

    csv_content = output.getvalue()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=comparacion_ab.csv"},
    )


@router.get("/export/json")
def export_json(
    file_a: Optional[str] = Query(None),
    file_b: Optional[str] = Query(None),
    _: object = Depends(require_role(*ALLOWED_ROLES)),
):
    """Exporta la comparación A/B como JSON."""
    comparison = compare_scenarios(file_a=file_a, file_b=file_b, _=None)
    return comparison


@router.get("/{filename}")
def get_result(
    filename: str,
    _: object = Depends(require_role(*ALLOWED_ROLES)),
):
    """Devuelve un archivo de resultados específico."""
    # Prevent path traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(400, "Nombre de archivo inválido")
    if not filename.endswith(".json"):
        raise HTTPException(400, "Solo archivos .json permitidos")

    path = _get_results_dir() / filename
    if not path.exists():
        raise HTTPException(404, f"Archivo no encontrado: {filename}")
    return _load_result(path)


def _build_comparison(data_a: dict, data_b: dict, file_a: str, file_b: str) -> dict:
    """Construye el reporte de comparación A/B."""
    cat_acc_a = data_a.get("categoria", {}).get("accuracy", None)
    cat_acc_b = data_b.get("categoria", {}).get("accuracy", None)
    pri_acc_a = data_a.get("prioridad", {}).get("accuracy", None)
    pri_acc_b = data_b.get("prioridad", {}).get("accuracy", None)
    lat_a = data_a.get("latency_ms", {}).get("mean", None)
    lat_b = data_b.get("latency_ms", {}).get("mean", None)
    cat_f1_a = data_a.get("categoria", {}).get("macro_f1", None)
    cat_f1_b = data_b.get("categoria", {}).get("macro_f1", None)

    def delta(a, b):
        if a is None or b is None:
            return None
        return round(b - a, 4)

    rows = [
        {"metric": "Accuracy Categoría", "scenario_a": cat_acc_a, "scenario_b": cat_acc_b, "delta": delta(cat_acc_a, cat_acc_b)},
        {"metric": "Accuracy Prioridad", "scenario_a": pri_acc_a, "scenario_b": pri_acc_b, "delta": delta(pri_acc_a, pri_acc_b)},
        {"metric": "Macro F1 Categoría", "scenario_a": cat_f1_a, "scenario_b": cat_f1_b, "delta": delta(cat_f1_a, cat_f1_b)},
        {"metric": "Latencia Media (ms)", "scenario_a": lat_a, "scenario_b": lat_b, "delta": delta(lat_a, lat_b)},
    ]

    # Time reduction calculation
    time_reduction = None
    if lat_a and lat_b and lat_a > 0:
        time_reduction = round((lat_a - lat_b) / lat_a, 4)

    # Error reduction (via abstenciones + fallos)
    abs_a = data_a.get("abstenciones", 0)
    fallos_a = data_a.get("fallos", 0)
    abs_b = data_b.get("abstenciones", 0)
    fallos_b = data_b.get("fallos", 0)
    total_a = data_a.get("total_tickets", 1)
    total_b = data_b.get("total_tickets", 1)
    error_rate_a = (abs_a + fallos_a) / total_a if total_a else None
    error_rate_b = (abs_b + fallos_b) / total_b if total_b else None

    return {
        "file_a": file_a,
        "file_b": file_b,
        "scenario_a": {
            "total_tickets": data_a.get("total_tickets"),
            "clasificados": data_a.get("clasificados"),
            "abstenciones": abs_a,
            "fallos": fallos_a,
            "categoria_accuracy": cat_acc_a,
            "prioridad_accuracy": pri_acc_a,
            "categoria_macro_f1": cat_f1_a,
            "latency_mean_ms": lat_a,
            "etiquetas_validadas": data_a.get("etiquetas_validadas", False),
            "timestamp": data_a.get("timestamp_utc"),
        },
        "scenario_b": {
            "total_tickets": data_b.get("total_tickets"),
            "clasificados": data_b.get("clasificados"),
            "abstenciones": abs_b,
            "fallos": fallos_b,
            "categoria_accuracy": cat_acc_b,
            "prioridad_accuracy": pri_acc_b,
            "categoria_macro_f1": cat_f1_b,
            "latency_mean_ms": lat_b,
            "mock_mode": data_b.get("mock_mode", False),
            "llm_configured": data_b.get("llm_configured", False),
            "etiquetas_validadas": data_b.get("etiquetas_validadas", False),
            "timestamp": data_b.get("timestamp_utc"),
        },
        "comparison_rows": rows,
        "derived": {
            "time_reduction": time_reduction,
            "error_rate_a": error_rate_a,
            "error_rate_b": error_rate_b,
        },
        "meta_targets": {
            "categoria_accuracy": 0.90,
            "prioridad_accuracy": 0.85,
            "latency_mean_ms": 10000.0,
            "time_reduction": 0.60,
        },
        "caveat": (
            "Métricas orientativas hasta validación humana de etiquetas. "
            "No declarar metas alcanzadas sin evidencia real."
        ),
    }
