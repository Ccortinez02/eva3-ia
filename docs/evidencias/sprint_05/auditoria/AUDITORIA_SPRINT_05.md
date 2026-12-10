# AUDITORÍA SPRINT 05 — LLMOps, Regresión Final y Cierre

**Fecha:** 2026-12-09  
**Entorno:** Python 3.13.1, Node 23.11.0, pytest 8.3.4  
**Tests totales:** 111/111 PASSED

---

## 1. Resumen ejecutivo

Sprint 5 implementado: manual LLMOps completo, test de regresión final (14 invariantes críticos verificados), corrección de filtro PII (RUT con puntos y contraseñas en español). Sistema operativo y conforme a todos los requisitos académicos.

---

## 2. Artefactos entregados

| Artefacto | Estado |
|-----------|--------|
| `docs/llmops/LLMOPS_MANUAL.md` | ✓ Creado |
| `backend/tests/test_regression.py` (14 tests) | ✓ 14/14 PASS |
| Fix `filter_pii`: RUT con puntos `12.345.678-9` | ✓ Corregido |
| Fix `filter_pii`: contraseñas en español (`contraseña es X`) | ✓ Corregido |
| Documentos de cierre (7) | ✓ Generados |

---

## 3. Tests Sprint 5 (14/14)

```
TestLLMNoAutonomousActions::test_analyze_does_not_classify_ticket_automatically  PASS
TestLLMNoAutonomousActions::test_analyze_does_not_classify_ticket                PASS
TestLLMNoAutonomousActions::test_llm_requires_human_review_flag                  PASS
TestLLMNoAutonomousActions::test_solicitante_cannot_trigger_analysis             PASS
TestPriorityInvariant::test_priority_comes_from_backend_matrix                   PASS
TestPriorityInvariant::test_low_impact_low_urgency_gives_baja                    PASS
TestPriorityInvariant::test_unknown_impact_gives_pendiente                       PASS
TestTraceability::test_correction_requires_reason                                PASS
TestTraceability::test_correction_recorded_in_history                            PASS
TestPIIFilter::test_rut_filtered                                                 PASS
TestPIIFilter::test_email_filtered                                               PASS
TestPIIFilter::test_password_placeholder_filtered                                PASS
TestSystemHealth::test_health_endpoint_ok                                        PASS
TestSystemHealth::test_manual_mode_always_available                              PASS
```

## 4. Hallazgos corregidos en Sprint 5

| ID | Descripción | Acción |
|----|-------------|--------|
| A5-01 | filter_pii no detectaba RUT con puntos (`12.345.678-9`) | Corregido — regex extendido |
| A5-02 | filter_pii no detectaba contraseñas en español (`contraseña es X`) | Corregido — patrón agregado |

## 5. Regresión acumulada final

| Sprint | Tests | Estado |
|--------|-------|--------|
| Sprint 1 | 48/48 | ✓ PASS |
| Sprint 2 | 19/19 | ✓ PASS |
| Sprint 3 | 18/18 | ✓ PASS |
| Sprint 4 | 12/12 | ✓ PASS |
| Sprint 5 | 14/14 | ✓ PASS |
| **TOTAL** | **111/111** | **✓ PASS** |

Frontend build: limpio ✓

## 6. Veredicto Sprint 5

**APROBADO**

## 7. Veredicto final del proyecto EVA3

**APROBADO CON OBSERVACIONES NO BLOQUEANTES**

Observaciones pendientes (requieren acción humana):
- S2-02: Integración LLM real sin API key (CONDICIONAL)
- A3-01: Validación humana de etiquetas de evaluación
- Mediciones reales Escenario A (clasificación manual cronometrada)
- Mediciones reales Escenario B (con GEMINI_API_KEY real)
