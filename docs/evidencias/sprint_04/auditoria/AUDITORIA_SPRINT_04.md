# AUDITORÍA SPRINT 04 — Comparación A/B y Exportación

**Fecha:** 2026-12-09  
**Entorno:** Python 3.13.1, Node 23.11.0, pytest 8.3.4  
**Tests totales:** 97/97 PASSED (48 S1 + 19 S2 + 18 S3 + 12 S4)

---

## 1. Resumen ejecutivo

Sprint 4 implementado: infraestructura de comparación A/B, endpoints de resultados, exportación CSV/JSON y MetricsPage mejorada con tabla comparativa y cumplimiento de metas.

---

## 2. Artefactos entregados

| Artefacto | Estado |
|-----------|--------|
| `backend/app/routes/results_routes.py` | ✓ Creado |
| `GET /api/results` — lista archivos de resultados | ✓ Operativo |
| `GET /api/results/{filename}` — resultado específico | ✓ Operativo |
| `GET /api/results/compare` — comparación A/B | ✓ Operativo |
| `GET /api/results/export/csv` — exportación CSV | ✓ Operativo |
| `GET /api/results/export/json` — exportación JSON | ✓ Operativo |
| `frontend/src/pages/MetricsPage.tsx` — mejorado | ✓ Actualizado |
| `backend/tests/test_comparison.py` (12 tests) | ✓ 12/12 PASS |

---

## 3. Tests Sprint 4 (12/12)

```
TestBuildComparison::test_comparison_has_required_keys  PASS
TestBuildComparison::test_delta_calculated              PASS
TestBuildComparison::test_time_reduction_calculated     PASS
TestBuildComparison::test_scenario_b_abstenciones_recorded PASS
TestBuildComparison::test_caveat_present                PASS
TestBuildComparison::test_meta_targets_present          PASS
TestResultsEndpoints::test_list_results_requires_auth   PASS
TestResultsEndpoints::test_list_results_returns_structure PASS
TestResultsEndpoints::test_solicitante_cannot_access_results PASS
TestResultsEndpoints::test_compare_returns_404_when_no_results PASS
TestResultsEndpoints::test_path_traversal_blocked       PASS
TestResultsEndpoints::test_compare_with_mock_files      PASS
```

## 4. Seguridad verificada

- Path traversal bloqueado en `GET /api/results/{filename}` ✓
- Solo roles tecnico/supervisor/administrador acceden a resultados ✓
- Archivos solo desde RESULTS_DIR, sin acceso a rutas arbitrarias ✓

## 5. Hallazgos

| ID | Descripción | Severidad | Estado |
|----|-------------|-----------|--------|
| A4-01 | Comparación real requiere archivos de evaluación (escenarios A y B ejecutados) | Medio | Aceptado — pendiente ejecución con datos reales |
| A4-02 | MetricsPage muestra comparación solo con botón explícito del operador | Bajo | Decisión de diseño — sin auto-fetch |

## 6. Regresión acumulada

- Sprint 1: 48/48 PASS ✓
- Sprint 2: 19/19 PASS ✓
- Sprint 3: 18/18 PASS ✓
- Sprint 4: 12/12 PASS ✓
- **Total: 97/97 PASS ✓**
- Frontend build: limpio ✓

## 7. Veredicto

**APROBADO**
