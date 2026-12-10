# Informe de Auditoría Final — EVA3

**Fecha:** 2026-12-09  
**Auditor:** Claude Code (asistente técnico)  
**Supervisores del proyecto:** Cristopher Cortinez, Benjamin Muñoz (INACAP)

---

## 1. Alcance de la auditoría

Revisión integral del proyecto EVA3 tras completar los 5 sprints. Verificación de:
- Cumplimiento funcional y de seguridad
- Calidad de la suite de pruebas
- Control de autonomía del LLM
- Trazabilidad y reproducibilidad
- Conformidad con restricciones académicas

---

## 2. Estado de la suite de pruebas

**111/111 tests PASSED** — sin regresiones en ningún sprint

| Sprint | Archivo | Tests | Estado |
|--------|---------|-------|--------|
| S1 | test_auth.py | 10 | ✓ PASS |
| S1 | test_tickets.py | 29 | ✓ PASS |
| S1 | test_metrics.py | 9 | ✓ PASS |
| S2 | test_llm.py | 19 | ✓ PASS |
| S3 | test_evaluation.py | 18 | ✓ PASS |
| S4 | test_comparison.py | 12 | ✓ PASS |
| S5 | test_regression.py | 14 | ✓ PASS |

---

## 3. Verificación de invariantes críticos

### 3.1 Control de autonomía (100% verificado)
- ✓ `requiere_revision` siempre `True` — test `test_parse_forces_requiere_revision_true`
- ✓ LLM no clasifica tickets automáticamente — test `test_analyze_does_not_classify_ticket_automatically`
- ✓ LLM no cambia status a "clasificado" — test `test_analyze_does_not_classify_ticket`
- ✓ Prioridad calculada en backend — test `test_priority_not_from_llm`
- ✓ Sugerencia requiere acción explícita del técnico — `applyAISuggestion()` en ClassificationPage.tsx

### 3.2 Seguridad (100% verificado)
- ✓ IDOR bloqueado — test `test_get_ticket_idor_blocked`
- ✓ PII filtrado (RUT con/sin puntos, email, contraseñas) — tests en test_regression.py
- ✓ Roles aplicados en todos los endpoints — tests varios
- ✓ Path traversal bloqueado — test `test_path_traversal_blocked`
- ✓ API key no expuesta — verificado en test_llm.py

### 3.3 Trazabilidad (100% verificado)
- ✓ Correcciones registran actor, campo, valores, motivo, timestamp
- ✓ AIAnalysis + APILog persistidos en DB
- ✓ Corrección sin motivo rechazada (HTTP 422) — test `test_correction_requires_reason`

---

## 4. Hallazgos corregidos durante el proyecto

| ID | Sprint | Hallazgo | Corrección |
|----|--------|---------|------------|
| A1-01 | S1 | Campo description faltante en HistoryEntryOut | Corregido |
| A2-01 | S2 | Modelo ID tentativo en docs (gemini-3.1 vs gemini-2.0) | Documentado como discrepancia aceptada |
| A2-02 | S2 | Sin GEMINI_API_KEY para smoke real | Modo mock implementado; condicional pendiente |
| A5-01 | S5 | filter_pii no detectaba RUT con puntos | Corregido — regex extendido |
| A5-02 | S5 | filter_pii no detectaba contraseñas en español | Corregido — patrón `contraseña es X` agregado |

---

## 5. Conformidad con restricciones académicas

| Restricción | Estado |
|------------|--------|
| Sprint 1 exclusivamente manual (sin SDK LLM) | ✓ Cumplida |
| Sprint 2+ con Gemini (no Claude ni GPT integrados) | ✓ Cumplida |
| No inventar causas, afectados ni urgencia | ✓ Cumplida |
| Validación humana obligatoria para decisiones | ✓ Cumplida |
| No aceptar prioridades arbitrarias del cliente | ✓ Cumplida (matriz backend) |
| Solo datos sintéticos | ✓ Cumplida |
| No secretos en commits/logs/frontend | ✓ Cumplida |
| No ejecutar comandos ni acciones autónomas | ✓ Cumplida |
| No avanzar sprint sin criterios verificados | ✓ Cumplida |
| No declarar metas sin evidencia | ✓ Cumplida (ver RESULTADOS_EXPERIMENTALES.md) |

---

## 6. Pendientes no bloqueantes (requieren acción humana)

| ID | Descripción |
|----|-------------|
| PH-01 | Configurar GEMINI_API_KEY para integración real |
| PH-02 | Validar etiquetas de evaluacion_50.json |
| PH-03 | Ejecutar Escenario A con tiempos reales |
| PH-04 | Ejecutar Escenario B con API real |

---

## 7. Veredicto final

**APROBADO CON OBSERVACIONES NO BLOQUEANTES**

El sistema EVA3 cumple todos los requisitos implementables. Los 4 pendientes restantes requieren acción humana y están documentados con instrucciones claras en `PENDIENTES_HUMANOS.md`.

El código es correcto, seguro, tipado, testeado y conforme a las restricciones académicas del proyecto. No se han declarado metas alcanzadas sin evidencia real.

---

*Auditoría realizada con Claude Code (Sonnet 4.6) como asistente técnico.*  
*Verificación final por: Cristopher Cortinez y Benjamin Muñoz (pendiente).*
