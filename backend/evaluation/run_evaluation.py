"""
Script de evaluación reproducible para EVA3.

Modos:
  --scenario A   Clasificación manual (referencia sin IA)
  --scenario B   Clasificación asistida con LLM
  --dataset      Ruta al JSON de evaluación (default: datasets/evaluacion_50.json)
  --results-dir  Directorio de salida (default: results/)
  --mock         Forzar modo mock aunque haya API key

Uso:
  cd backend
  python -m evaluation.run_evaluation --scenario A --mock
  python -m evaluation.run_evaluation --scenario B
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from evaluation.metrics import build_evaluation_report, accuracy, macro_f1, latency_stats  # noqa: E402


PRIORITY_MATRIX = {
    ("alto", "alta"): "critica",
    ("alto", "media"): "alta",
    ("alto", "baja"): "media",
    ("medio", "alta"): "alta",
    ("medio", "media"): "media",
    ("medio", "baja"): "baja",
    ("bajo", "alta"): "media",
    ("bajo", "media"): "baja",
    ("bajo", "baja"): "baja",
}


def calculate_priority(impacto: str, urgencia: str) -> str:
    """Matriz determinista de prioridad (backend)."""
    key = (impacto.lower(), urgencia.lower())
    if "desconocido" in key:
        return "pendiente_informacion"
    return PRIORITY_MATRIX.get(key, "pendiente_informacion")


def load_dataset(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data


def run_scenario_a(tickets: list[dict]) -> tuple[list[str], list[str], list[str], list[str], list[float]]:
    """
    Escenario A: clasificación manual determinista.
    Usa las etiquetas de referencia como si fueran el resultado del operador.
    NOTA: en la evaluación real, el operador clasifica cada ticket manualmente y
    registra el tiempo — este script simula el proceso con los datos de referencia.
    Los tiempos en modo simulado son 0 (a registrar manualmente).
    """
    preds_cat = []
    refs_cat = []
    preds_pri = []
    refs_pri = []
    latencies = []

    for ticket in tickets:
        ref_cat = ticket.get("etiqueta_categoria", "otros")
        ref_imp = ticket.get("etiqueta_impacto", "desconocido")
        ref_urg = ticket.get("etiqueta_urgencia", "desconocido")
        ref_pri = ticket.get("etiqueta_prioridad", "pendiente_informacion")

        pred_pri = calculate_priority(ref_imp, ref_urg)

        preds_cat.append(ref_cat)
        refs_cat.append(ref_cat)
        preds_pri.append(pred_pri)
        refs_pri.append(ref_pri)
        latencies.append(0.0)

    return preds_cat, refs_cat, preds_pri, refs_pri, latencies


def run_scenario_b(tickets: list[dict], force_mock: bool = False) -> tuple[list[str], list[str], list[str], list[str], list[float], int, int]:
    """
    Escenario B: clasificación asistida por LLM.
    Llama al servicio LLM por cada ticket (o mock si no hay API key).
    """
    from app.llm_service import analyze_ticket
    from app.config import settings

    preds_cat = []
    refs_cat = []
    preds_pri = []
    refs_pri = []
    latencies = []
    abstenciones = 0
    fallos = 0

    has_key = bool(settings.gemini_api_key)
    if not has_key and not force_mock:
        print("[WARN] GEMINI_API_KEY no configurada → usando mock", file=sys.stderr)

    for i, ticket in enumerate(tickets, 1):
        ref_cat = ticket.get("etiqueta_categoria", "otros")
        ref_imp = ticket.get("etiqueta_impacto", "desconocido")
        ref_urg = ticket.get("etiqueta_urgencia", "desconocido")
        ref_pri = ticket.get("etiqueta_prioridad", "pendiente_informacion")

        titulo = ticket.get("titulo", "")
        descripcion = ticket.get("descripcion", "")

        t0 = time.perf_counter()
        try:
            result = analyze_ticket(titulo, descripcion, force_mock=force_mock or not has_key)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            if result.get("mode") == "manual":
                abstenciones += 1
                pred_cat = "otros"
                pred_pri = "pendiente_informacion"
            elif result.get("is_valid_json") and result.get("parsed"):
                parsed = result["parsed"]
                pred_cat = parsed.get("categoria", "otros")
                pred_imp = parsed.get("impacto_detectado", ref_imp)
                pred_urg = parsed.get("urgencia_detectada", ref_urg)
                pred_pri = calculate_priority(pred_imp, pred_urg)
            else:
                abstenciones += 1
                pred_cat = "otros"
                pred_pri = "pendiente_informacion"

        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            fallos += 1
            pred_cat = "otros"
            pred_pri = "pendiente_informacion"
            print(f"  [ERROR] ticket {ticket.get('id','?')}: {exc}", file=sys.stderr)

        preds_cat.append(pred_cat)
        refs_cat.append(ref_cat)
        preds_pri.append(pred_pri)
        refs_pri.append(ref_pri)
        latencies.append(elapsed_ms)

        if i % 10 == 0:
            print(f"  Procesados: {i}/{len(tickets)}", file=sys.stderr)

    return preds_cat, refs_cat, preds_pri, refs_pri, latencies, abstenciones, fallos


def save_results(report: dict, results_dir: Path, scenario: str) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = results_dir / f"scenario_{scenario}_{ts}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluación EVA3")
    parser.add_argument("--scenario", choices=["A", "B"], required=True)
    parser.add_argument(
        "--dataset",
        default=str(ROOT / "datasets" / "evaluacion_50.json"),
    )
    parser.add_argument("--results-dir", default=str(ROOT / "results"))
    parser.add_argument("--mock", action="store_true", help="Forzar modo mock en escenario B")
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        print(f"[ERROR] Dataset no encontrado: {dataset_path}", file=sys.stderr)
        sys.exit(1)

    tickets = load_dataset(dataset_path)
    validados = all(t.get("etiquetas_validadas_por_integrantes", False) for t in tickets)
    if not validados:
        print(
            "[WARN] etiquetas_validadas_por_integrantes=false — "
            "las métricas son orientativas hasta validación humana",
            file=sys.stderr,
        )

    print(f"[INFO] Escenario {args.scenario} — {len(tickets)} tickets", file=sys.stderr)

    if args.scenario == "A":
        preds_cat, refs_cat, preds_pri, refs_pri, latencies = run_scenario_a(tickets)
        report = build_evaluation_report(
            scenario="A",
            predictions_categoria=preds_cat,
            references_categoria=refs_cat,
            predictions_prioridad=preds_pri,
            references_prioridad=refs_pri,
            latencies_ms=latencies,
            denominador=len(tickets),
        )
        report["nota"] = (
            "Escenario A: línea de base manual. "
            "Los tiempos son 0 (simulado); registrar tiempos reales manualmente."
        )
    else:
        preds_cat, refs_cat, preds_pri, refs_pri, latencies, abs_, fallos = run_scenario_b(
            tickets, force_mock=args.mock
        )
        report = build_evaluation_report(
            scenario="B",
            predictions_categoria=preds_cat,
            references_categoria=refs_cat,
            predictions_prioridad=preds_pri,
            references_prioridad=refs_pri,
            latencies_ms=latencies,
            abstenciones=abs_,
            fallos=fallos,
            denominador=len(tickets),
        )
        report["llm_configured"] = bool(os.getenv("GEMINI_API_KEY"))
        report["mock_mode"] = args.mock or not bool(os.getenv("GEMINI_API_KEY"))

    report["dataset"] = str(dataset_path)
    report["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
    report["etiquetas_validadas"] = validados

    out_path = save_results(report, Path(args.results_dir), args.scenario)
    print(f"[OK] Resultados guardados: {out_path}", file=sys.stderr)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
