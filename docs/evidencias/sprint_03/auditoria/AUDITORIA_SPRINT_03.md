# AUDITORÍA SPRINT 03 — Datasets y Métricas de Evaluación

**Fecha:** 2026-12-09  
**Entorno:** Python 3.13.1, pytest 8.3.4  
**Tests totales:** 85/85 PASSED (48 S1 + 19 S2 + 18 S3)

---

## 1. Resumen ejecutivo

Sprint 3 implementado: datasets sintéticos creados, módulo de métricas funcional, script de evaluación reproducible. Los datasets requieren validación humana antes de usarse en evaluación formal.

---

## 2. Artefactos entregados

| Artefacto | Estado |
|-----------|--------|
| `datasets/ajuste_10.json` (10 tickets) | ✓ Creado |
| `datasets/evaluacion_50.json` (50 tickets) | ✓ Creado, pendiente validación |
| `datasets/pruebas_operativas_15.json` (PO-01..PO-15) | ✓ Creado |
| `datasets/README.md` | ✓ Creado |
| `backend/evaluation/metrics.py` | ✓ Creado |
| `backend/evaluation/run_evaluation.py` | ✓ Creado |
| `backend/tests/test_evaluation.py` (18 tests) | ✓ 18/18 PASS |

---

## 3. Tests Sprint 3 (18/18)

```
TestAccuracy::test_perfect                         PASS
TestAccuracy::test_partial                         PASS
TestAccuracy::test_empty_returns_zero              PASS
TestAccuracy::test_length_mismatch_raises          PASS
TestMacroF1::test_perfect_binary                   PASS
TestMacroF1::test_all_wrong_gives_zero             PASS
TestMacroF1::test_per_class_keys_present           PASS
TestMacroF1::test_empty_returns_zero               PASS
TestConfusionMatrix::test_diagonal                 PASS
TestConfusionMatrix::test_off_diagonal             PASS
TestLatencyStats::test_single                      PASS
TestLatencyStats::test_empty                       PASS
TestLatencyStats::test_percentiles                 PASS
TestBuildReport::test_report_has_required_keys     PASS
TestBuildReport::test_categoria_accuracy_calculated PASS
TestBuildReport::test_meets_target_structure        PASS
TestBuildReport::test_abstenciones_recorded         PASS
TestBuildReport::test_scenario_a_baseline           PASS
```

## 4. Hallazgos

| ID | Descripción | Severidad | Estado |
|----|-------------|-----------|--------|
| A3-01 | etiquetas_validadas_por_integrantes=false en todos los datasets | Alto | BLOQUEANTE para evaluación real — requiere revisión humana |
| A3-02 | Escenario A usa tiempos = 0 (simulado) | Medio | Aceptado — tiempos reales se registran manualmente |
| A3-03 | PO-10, PO-14 marcados como pendiente_api_real | Medio | Aceptado — requieren GEMINI_API_KEY |

## 5. Acciones humanas requeridas

1. Ambos integrantes revisan etiquetas de `evaluacion_50.json` independientemente
2. Consensuar discrepancias y marcar `etiquetas_validadas_por_integrantes: true`
3. Registrar hash SHA-256 del archivo como evidencia de congelamiento
4. Ejecutar evaluación real con GEMINI_API_KEY para Escenario B

## 6. Regresión acumulada

- Sprint 1: 48/48 PASS ✓
- Sprint 2: 19/19 PASS ✓
- Sprint 3: 18/18 PASS ✓
- **Total: 85/85 PASS ✓**

## 7. Veredicto

**APROBADO CON OBSERVACIONES NO BLOQUEANTES**

- Código y tests: PASS ✓
- A3-01 BLOQUEANTE solo para ejecución de evaluación formal, no para el sprint en sí
- Acción requerida: validación humana de etiquetas antes de reportar métricas finales
