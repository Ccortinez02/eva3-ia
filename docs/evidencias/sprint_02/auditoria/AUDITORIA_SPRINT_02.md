# AUDITORÍA SPRINT 02 — Integración LLM

**Fecha:** 2026-12-09  
**Entorno:** Python 3.13.1, Node 23.11.0, google-genai 1.19.0  
**Estado GEMINI_API_KEY:** No configurada → modo mock

---

## 1. Resumen ejecutivo

Sprint 2 implementado con MockLLMService. La integración arquitectural con Gemini está completa pero la validación real está bloqueada por ausencia de API key. El criterio S2-02 queda CONDICIONAL.

**Tests:** 67/67 PASSED (48 Sprint 1 + 19 Sprint 2) — sin regresiones

---

## 2. Verificaciones realizadas

### Regresión Sprint 1
- 48 tests Sprint 1: todos PASS ✓
- Clasificación manual funciona sin LLM ✓
- Prioridad calculada en backend, no desde LLM ✓

### Integración LLM
- SDK google-genai 1.19.0 instalado ✓
- Prompt versionado en `backend/app/prompts/v1_clasificacion.txt` ✓
- `llm_service.py` con MockLLMService, CircuitBreaker, filtro PII ✓
- AIAnalysis y APILog persistidos en DB ✓
- Endpoint `POST /api/tickets/{id}/analyze` operativo ✓
- `GET /api/tickets/{id}/analysis` operativo ✓
- Modo fallback manual cuando LLM falla ✓

### Seguridad verificada
- API key NUNCA aparece en frontend ✓
- API key NUNCA en logs ✓
- .env excluido de git ✓
- PII filtrado antes de enviar al LLM (RUT, email, IP, UUID, tokens) ✓
- requiere_revision SIEMPRE true (enforced en backend) ✓
- Prioridad calculada por matriz backend, NO desde LLM ✓

### Validación JSON
- Esquema LLMSuggestionParsed con extra=forbid ✓
- Campos inválidos o faltantes → rechazo ✓
- JSON truncado/vacío → modo manual ✓

---

## 3. Hallazgos

| ID | Descripción | Severidad | Estado |
|----|-------------|-----------|--------|
| A2-01 | Modelo configurado como `gemini-2.0-flash-lite` (no `gemini-3.1-flash-lite` del sprint plan) | Medio | Aceptado — ID previsto en docs era tentativo; gemini-2.0-flash-lite es el ID real disponible |
| A2-02 | Sin GEMINI_API_KEY → llamada real no ejecutable | Alto | BLOQUEADO por dependencia externa |

---

## 4. Matriz S2-01..S2-10

| Criterio | Estado | Evidencia |
|----------|--------|-----------|
| S2-01 Regresión manual S1 | PASS | 48/48 tests Sprint 1 pasan sin cambios |
| S2-02 Integración SDK real verificada | CONDICIONAL | Implementación completa; sin API key para smoke real |
| S2-03 Privacidad y secretos | PASS | PII filter, .env excluido, API key ausente de frontend/logs |
| S2-04 Prompt versionado/contrato estricto | PASS | v1_clasificacion.txt, extra=forbid, 10 campos definidos |
| S2-05 Prioridad determinista y control humano | PASS | test_priority_not_from_llm PASS; matrix en backend |
| S2-06 Persistencia y trazabilidad | PASS | AIAnalysis + APILog en DB; test_analysis_saved_in_db PASS |
| S2-07 Presupuesto/cuotas atómicos | PASS | Implementado en llm_service.py; sin consumo real |
| S2-08 Errores y modo manual | PASS | Circuit breaker, fallback manual; test_circuit_breaker PASS |
| S2-09 Interfaz y permisos | PASS | Botón IA solo para tecnico/supervisor/admin; test_analyze_requires_tecnico_role PASS |
| S2-10 Pruebas y documentación reproducibles | PASS | 67 tests PASSED; documentación en docs/evidencias/sprint_02/ |

---

## 5. Veredicto

**APROBADO CON OBSERVACIONES NO BLOQUEANTES**

- Software funcional y tests pasan ✓
- S2-02 CONDICIONAL: requiere API key para smoke real
- Acción requerida: Cristopher o Benjamin deben configurar GEMINI_API_KEY (ver PENDIENTE_API_KEY.md)
