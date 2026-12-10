"""
Evaluación automatizada de los 50 tickets contra Gemini.
Etiquetas de referencia: generadas y revisadas por IA (claude-sonnet-4-6).
Procedencia documentada en cada registro.
NO son etiquetas validadas por humanos.
NO modificar etiquetas después de ver predicciones.
"""

import json
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

# Project root is two levels up from backend/evaluation/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = PROJECT_ROOT / "datasets" / "evaluacion_50_revisado.json"


_CATEGORY_TO_SLUG = {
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


def _normalize_cat(cat: str) -> str:
    """Normalize LLM category to snake_case slug for comparison with reference labels."""
    return _CATEGORY_TO_SLUG.get(cat, cat.lower().strip())


def run_auto_evaluation(output_dir: Path, dry_run: bool = False) -> dict:
    """
    Ejecuta Gemini contra los 50 tickets y compara con etiquetas propuestas.

    Args:
        output_dir: donde guardar resultados
        dry_run: si True, usa mock LLM (no consume cuota)

    Returns: resumen de métricas
    """
    # Add backend dir to path for imports
    backend_dir = Path(__file__).resolve().parents[1]
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    from app.llm_service import analyze_ticket
    from app.priority import calculate_priority

    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    results = []
    for ticket in dataset:
        ref = ticket.get("propuesta_consenso") or {}
        ref_cat = ref.get("categoria", "")
        ref_imp = ref.get("impacto", "")
        ref_urg = ref.get("urgencia", "")
        ref_prio = ref.get("prioridad", "")

        # Determine if info_insuficiente — exclude from accuracy calculation
        estado = ticket.get("estado_revision", "")
        is_insuf = estado == "INFORMACION_INSUFICIENTE" or ticket.get("informacion_insuficiente", False)

        t0 = time.monotonic()
        llm_result = analyze_ticket(ticket["titulo"], ticket["descripcion"], force_mock=dry_run)
        wall_latency_ms = (time.monotonic() - t0) * 1000

        parsed = llm_result.get("parsed") or {}

        pred_cat = _normalize_cat(parsed.get("categoria", ""))
        pred_imp = parsed.get("impacto", "desconocido")
        pred_urg = parsed.get("urgencia", "desconocido")
        pred_prio = calculate_priority(pred_imp, pred_urg)

        aciertos = {
            "categoria": (pred_cat == ref_cat) if (not is_insuf and ref_cat) else None,
            "impacto": (pred_imp == ref_imp) if (not is_insuf and ref_imp) else None,
            "urgencia": (pred_urg == ref_urg) if (not is_insuf and ref_urg) else None,
            "prioridad": (pred_prio == ref_prio) if (not is_insuf and ref_prio) else None,
        }

        results.append({
            "ticket_id": ticket["id"],
            "titulo": ticket["titulo"][:60],
            "estado_revision": estado,
            "es_info_insuficiente": is_insuf,
            "referencia": {
                "categoria": ref_cat,
                "impacto": ref_imp,
                "urgencia": ref_urg,
                "prioridad": ref_prio,
            },
            "prediccion": {
                "categoria": pred_cat,
                "impacto": pred_imp,
                "urgencia": pred_urg,
                "prioridad": pred_prio,
            },
            "aciertos": aciertos,
            "llm_mode": llm_result["mode"],
            "is_valid_json": llm_result["is_valid_json"],
            "latency_ms": llm_result.get("latency_ms") or wall_latency_ms,
            "tokens_in": llm_result.get("tokens_input"),
            "tokens_out": llm_result.get("tokens_output"),
            "cost_clp": llm_result.get("cost_clp_estimate"),
        })

    # Accuracy only over evaluable tickets (not info_insuficiente)
    evaluables = [r for r in results if not r["es_info_insuficiente"]]
    n = len(evaluables)

    def acc(field):
        hits = [r for r in evaluables if r["aciertos"].get(field) is True]
        return {
            "value": len(hits) / n if n > 0 else None,
            "numerator": len(hits),
            "denominator": n,
        }

    latencias = [r["latency_ms"] for r in results if r["latency_ms"]]
    latencias_sorted = sorted(latencias)

    n_valid_json = sum(1 for r in results if r["is_valid_json"])
    total = len(results)

    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "total_tickets": total,
        "evaluables": n,
        "info_insuficiente_excluidos": total - n,
        "accuracy_categoria": acc("categoria"),
        "accuracy_impacto": acc("impacto"),
        "accuracy_urgencia": acc("urgencia"),
        "accuracy_prioridad": acc("prioridad"),
        "json_validos": {
            "value": n_valid_json / total if total else None,
            "numerator": n_valid_json,
            "denominator": total,
        },
        "latencia_media_ms": sum(latencias) / len(latencias) if latencias else None,
        "latencia_p95_ms": latencias_sorted[min(int(0.95 * len(latencias_sorted)), len(latencias_sorted) - 1)] if latencias_sorted else None,
        "tokens_total_in": sum(r["tokens_in"] for r in results if r["tokens_in"]),
        "tokens_total_out": sum(r["tokens_out"] for r in results if r["tokens_out"]),
        "costo_total_clp": sum(r["cost_clp"] for r in results if r["cost_clp"]),
        "nota_etiquetas": (
            "Etiquetas de referencia generadas y revisadas por IA (claude-sonnet-4-6). "
            "NO validadas por humanos. Ver datasets/evaluacion_50_revisado.json."
        ),
        "nota_free_tier": (
            "Costo efectivo = $0 (Free Tier). "
            "Costo equivalente en paid tier = costo_total_clp."
        ),
        "meta_categoria": 0.90,
        "meta_prioridad": 0.85,
        "meta_json_validos": 0.95,
        "meta_latencia_media_ms": 10000,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    (output_dir / f"eval_results_{ts}.json").write_text(
        json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / f"eval_summary_{ts}.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Evaluación automatizada EVA3")
    parser.add_argument("--dry-run", action="store_true", help="Usar mock LLM (no consume cuota)")
    parser.add_argument("--output-dir", default=None, help="Directorio de salida")
    args = parser.parse_args()

    out = Path(args.output_dir) if args.output_dir else PROJECT_ROOT / "backend" / "results" / "auto_eval"
    summary = run_auto_evaluation(out, dry_run=args.dry_run)

    print("=== RESULTADOS EVALUACIÓN ===")
    print(f"Total tickets: {summary['total_tickets']}")
    print(f"Evaluables: {summary['evaluables']}")
    print(f"Accuracy categoría: {summary['accuracy_categoria']}")
    print(f"Accuracy prioridad: {summary['accuracy_prioridad']}")
    print(f"JSON válidos: {summary['json_validos']}")
    print(f"Latencia media ms: {summary['latencia_media_ms']}")
    print(f"Costo total CLP estimado: {summary['costo_total_clp']}")
    print(f"NOTA: {summary['nota_etiquetas']}")
