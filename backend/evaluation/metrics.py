"""Métricas de evaluación para clasificación de tickets."""

from __future__ import annotations
from collections import defaultdict
from typing import Any


VALID_CATEGORIES = {
    "accesos_autenticacion",
    "conectividad_redes",
    "hardware",
    "software_aplicaciones",
    "sistemas_corporativos",
    "correo_electronico",
    "seguridad_informatica",
    "impresion_perifericos",
    "otros",
}

VALID_PRIORITIES = {"critica", "alta", "media", "baja", "pendiente_informacion"}


def accuracy(predictions: list[str], references: list[str]) -> dict[str, Any]:
    """
    Fraction of predictions matching the reference.
    Returns {value, numerator, denominator, note} — never divides by zero.
    """
    if len(predictions) != len(references):
        raise ValueError(
            f"Longitudes diferentes: {len(predictions)} predicciones vs {len(references)} referencias"
        )
    denominator = len(predictions)
    if denominator == 0:
        return {"value": None, "numerator": 0, "denominator": 0, "note": "Sin datos suficientes"}
    hits = sum(p == r for p, r in zip(predictions, references))
    return {
        "value": round(hits / denominator, 4),
        "numerator": hits,
        "denominator": denominator,
        "note": f"{hits}/{denominator} aciertos",
    }


def accuracy_float(predictions: list[str], references: list[str]) -> float:
    """Legacy float version for backwards compatibility with build_evaluation_report."""
    if not predictions:
        return 0.0
    if len(predictions) != len(references):
        raise ValueError(
            f"Longitudes diferentes: {len(predictions)} predicciones vs {len(references)} referencias"
        )
    hits = sum(p == r for p, r in zip(predictions, references))
    return hits / len(predictions)


def macro_f1(predictions: list[str], references: list[str]) -> dict[str, Any]:
    """
    Macro F1 and per-class F1.
    Classes with zero support are excluded from the macro average and noted.
    Returns {macro_f1, per_class, denominator, note, zero_support_classes}.
    """
    if not predictions:
        return {"macro_f1": None, "per_class": {}, "denominator": 0, "note": "Sin datos suficientes", "zero_support_classes": []}
    if len(predictions) != len(references):
        raise ValueError(
            f"Longitudes diferentes: {len(predictions)} predicciones vs {len(references)} referencias"
        )

    classes = sorted(set(references) | set(predictions))
    per_class_counts: dict[str, dict[str, int]] = {
        c: {"tp": 0, "fp": 0, "fn": 0} for c in classes
    }

    for pred, ref in zip(predictions, references):
        if pred == ref:
            per_class_counts[pred]["tp"] += 1
        else:
            per_class_counts[pred]["fp"] += 1
            per_class_counts[ref]["fn"] += 1

    per_class_f1: dict[str, float] = {}
    f1_values: list[float] = []
    zero_support: list[str] = []

    for cls in classes:
        tp = per_class_counts[cls]["tp"]
        fp = per_class_counts[cls]["fp"]
        fn = per_class_counts[cls]["fn"]
        support = tp + fn  # total actual instances of this class
        if support == 0:
            # Class appears in predictions but not in references — exclude from macro
            zero_support.append(cls)
            per_class_f1[cls] = None  # type: ignore
            continue
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )
        per_class_f1[cls] = round(f1, 4)
        f1_values.append(f1)

    macro = round(sum(f1_values) / len(f1_values), 4) if f1_values else None

    return {
        "macro_f1": macro,
        "per_class": per_class_f1,
        "denominator": len(predictions),
        "note": f"Macro F1 sobre {len(f1_values)} clases con soporte > 0",
        "zero_support_classes": zero_support,
    }


def reduction_pct(before: Optional[float], after: Optional[float]) -> dict[str, Any]:
    """
    Percentage reduction: (before - after) / before * 100.
    Returns {value, before, after, note} — None if inputs unavailable or before==0.
    """
    if before is None or after is None:
        return {"value": None, "before": before, "after": after, "note": "Datos insuficientes para calcular reducción"}
    if before == 0:
        return {"value": None, "before": before, "after": after, "note": "Denominador cero — valor de referencia es 0"}
    pct = round((before - after) / before * 100, 2)
    return {"value": pct, "before": before, "after": after, "note": f"Reducción de {before:.2f} a {after:.2f}"}


def consistency_rate(pair_results: list[tuple]) -> dict[str, Any]:
    """
    Fraction of equivalent ticket pairs that yielded the same result.
    pair_results: list of (result_a, result_b).
    Returns {value, pairs_tested, pairs_consistent, note}.
    """
    pairs_tested = len(pair_results)
    if pairs_tested == 0:
        return {"value": None, "pairs_tested": 0, "pairs_consistent": 0, "note": "Sin pares para evaluar"}
    consistent = sum(1 for a, b in pair_results if a == b)
    return {
        "value": round(consistent / pairs_tested, 4),
        "pairs_tested": pairs_tested,
        "pairs_consistent": consistent,
        "note": f"{consistent}/{pairs_tested} pares consistentes",
    }


def confusion_matrix(
    predictions: list[str], references: list[str]
) -> dict[str, dict[str, int]]:
    """
    Matriz de confusión como dict[ref][pred] = count.
    """
    classes = sorted(set(references) | set(predictions))
    matrix: dict[str, dict[str, int]] = {
        c: {c2: 0 for c2 in classes} for c in classes
    }
    for pred, ref in zip(predictions, references):
        if ref in matrix and pred in matrix[ref]:
            matrix[ref][pred] += 1
    return matrix


def latency_stats(latencies_ms: list[float]) -> dict[str, float]:
    """
    Estadísticas de latencia en ms.
    Retorna: min, max, mean, p50, p90, p95.
    """
    if not latencies_ms:
        return {"min": 0.0, "max": 0.0, "mean": 0.0, "p50": 0.0, "p90": 0.0, "p95": 0.0}

    sorted_ms = sorted(latencies_ms)
    n = len(sorted_ms)

    def percentile(p: float) -> float:
        idx = (p / 100) * (n - 1)
        lo = int(idx)
        hi = min(lo + 1, n - 1)
        frac = idx - lo
        return round(sorted_ms[lo] * (1 - frac) + sorted_ms[hi] * frac, 2)

    return {
        "min": round(min(sorted_ms), 2),
        "max": round(max(sorted_ms), 2),
        "mean": round(sum(sorted_ms) / n, 2),
        "p50": percentile(50),
        "p90": percentile(90),
        "p95": percentile(95),
        "count": float(n),
    }


def build_evaluation_report(
    scenario: str,
    predictions_categoria: list[str],
    references_categoria: list[str],
    predictions_prioridad: list[str],
    references_prioridad: list[str],
    latencies_ms: list[float],
    abstenciones: int = 0,
    fallos: int = 0,
    denominador: int | None = None,
) -> dict[str, Any]:
    """
    Construye el reporte completo de evaluación para un escenario (A o B).
    Preserva denominadores, abstenciones y fallos para transparencia académica.
    """
    total = denominador if denominador is not None else len(predictions_categoria)

    cat_acc = accuracy_float(predictions_categoria, references_categoria)
    pri_acc = accuracy_float(predictions_prioridad, references_prioridad)
    cat_acc_detail = accuracy(predictions_categoria, references_categoria)
    pri_acc_detail = accuracy(predictions_prioridad, references_prioridad)
    cat_f1 = macro_f1(predictions_categoria, references_categoria)
    pri_f1 = macro_f1(predictions_prioridad, references_prioridad)
    lat = latency_stats(latencies_ms)

    return {
        "scenario": scenario,
        "total_tickets": total,
        "clasificados": len(predictions_categoria),
        "abstenciones": abstenciones,
        "fallos": fallos,
        "categoria": {
            "accuracy": round(cat_acc, 4),
            "accuracy_detail": cat_acc_detail,
            "macro_f1": cat_f1["macro_f1"],
            "per_class_f1": cat_f1.get("per_class", {}),
        },
        "prioridad": {
            "accuracy": round(pri_acc, 4),
            "accuracy_detail": pri_acc_detail,
            "macro_f1": pri_f1["macro_f1"],
        },
        "latency_ms": lat,
        "meta_targets": {
            "categoria_accuracy_target": 0.90,
            "prioridad_accuracy_target": 0.85,
            "latency_mean_target_ms": 10000.0,
        },
        "meets_target": {
            "categoria": cat_acc >= 0.90,
            "prioridad": pri_acc >= 0.85,
            "latency": lat["mean"] <= 10000.0,
        },
    }
