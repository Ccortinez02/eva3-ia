# Evidencia de Integración Real LLM — Sprint 2

**Fecha:** 2026-12-09  
**Ejecutado por:** Claude Code (validación técnica autónoma)  
**Estado:** VALIDADO_REAL

---

## 1. Entorno

| Parámetro | Valor |
|---|---|
| SDK | google-genai 1.19.0 |
| Modelo configurado | gemini-3.1-flash-lite |
| Modelo de API (anterior) | gemini-2.0-flash-lite (no disponible en cuenta) |
| Modelo usado | **gemini-3.1-flash-lite** ✓ (coincide con spec académica) |
| Backend | FastAPI + Python 3.13.1 |
| Puerto de prueba | 8001 |

**Nota de modelo:** El modelo `gemini-2.0-flash-lite` no estaba disponible en la cuenta configurada. Se identificó `models/gemini-3.1-flash-lite` en la lista de modelos disponibles, que es exactamente el modelo objetivo especificado en el documento académico de Etapa 2. Se actualizó `config.py` y `backend/.env` con el ID correcto.

---

## 2. Ticket Sintético Enviado

**Ticket 1 (prueba directa por módulo):**
- **Título:** No puedo acceder al sistema de correo corporativo desde esta mañana
- **Descripción:** Desde las 08:30 no puedo iniciar sesión en Outlook. El sistema muestra el error 'Credenciales incorrectas' aunque cambié la contraseña ayer. Trabajo en el área de Finanzas y necesito el correo para enviar reportes urgentes al cierre de mes. Ya reinicié el computador dos veces sin resultado.

**Ticket 2 (prueba vía endpoint HTTP):**
- **Título:** Impresora de red no responde desde actualización de drivers
- **Descripción:** Después de actualizar los drivers de la impresora HP LaserJet el lunes, el equipo ya no puede imprimir. El error dice queue stuck. Otros usuarios del mismo piso reportan el mismo problema.

---

## 3. Filtro PII

Texto enviado al LLM después del filtrado (Ticket 1):
- Título: `No puedo acceder al sistema de correo corporativo desde esta mañana` (sin cambios — no contenía PII)
- Descripción: `Desde las 08:30 no puedo iniciar sesión en Outlook. El sistema muestra el error 'Credenciales incorrectas' aunque cambié la contraseña ayer. Trabajo en el área de Finanzas y necesito el correo para enviar reportes urgentes al cierre de mes. Ya reinicié el computador dos veces sin resultado.` (sin PII detectada)

---

## 4. Resultados de Llamadas Reales

### Ticket 1 — Llamada directa (python module)

| Métrica | Valor |
|---|---|
| Modo | **ai** (llamada real) |
| Model ID | gemini-3.1-flash-lite |
| Prompt version | v1 |
| Latencia | **2305 ms** |
| Tokens entrada | 519 |
| Tokens salida | 224 |
| Costo estimado | **0.106 CLP** |
| JSON válido | True |
| Error | None |
| Intentos | 1 |

**Respuesta parseada:**
| Campo | Valor |
|---|---|
| categoria | Correo electrónico |
| impacto | alto |
| urgencia | alta |
| resumen | Error de autenticación en Outlook tras cambio de contraseña, impidiendo el envío de reportes financieros urgentes. |
| requiere_revision | **True** (forzado por backend) |
| informacion_insuficiente | False |

**Prioridad calculada (backend matrix — NO desde LLM):**
- impacto=alto + urgencia=alta → `critica`
- El LLM sugirió `prioridad_sugerida: "alta"` pero el backend la calculó como `critica` por la matriz determinista ✓

---

### Ticket 2 — Llamada vía endpoint HTTP /api/tickets/{id}/analyze

| Métrica | Valor |
|---|---|
| Modo | **ai** (llamada real) |
| Model ID | gemini-3.1-flash-lite |
| is_valid_json | True |
| requires_human_review | **True** ✓ |
| prioridad_calculada | **alta** (backend: impacto=alto + urgencia=media) |
| Latencia | 2950 ms |
| Tokens entrada | 489 |
| Tokens salida | 238 |
| Costo estimado | 0.108 CLP |
| categoria sugerida | Impresión y periféricos |
| impacto sugerido | alto |
| urgencia sugerida | media |
| Analysis ID | d7b37a51-... |

---

## 5. Verificaciones de Seguridad y Corrección

| Verificación | Resultado |
|---|---|
| API key no aparece en logs ni respuestas | ✓ PASS |
| Prioridad calculada en backend, no desde LLM | ✓ PASS |
| requiere_revision forzado a True siempre | ✓ PASS |
| Análisis persistido en SQLite (AIAnalysis) | ✓ PASS |
| Ticket persistido ANTES de llamada LLM | ✓ PASS |
| Clasificación manual funciona sin LLM | ✓ PASS (test_manual_fallback_works_without_llm) |
| Solicitante no puede triggear análisis | ✓ PASS (403) |
| PII filtrado antes de enviar al LLM | ✓ PASS |

---

## 6. Defecto Corregido Durante Validación

**HAL-001:** `AnalyzeResponse` no incluía `prioridad_calculada` en el response HTTP.
- **Archivo:** `backend/app/schemas.py`, `backend/app/routes/analyze_routes.py`
- **Causa:** Campo omitido en el diseño original del schema
- **Corrección:** Añadido campo `prioridad_calculada: Optional[str]` calculado siempre por `calculate_priority()` del backend
- **Regresión:** 111/111 tests PASSED

---

## 7. Suite de Regresión Completa

**Resultado:** `111 passed, 0 failed` en 84.11s  
**Fecha de ejecución:** 2026-12-09  
**Comando:** `python -m pytest tests/ -v --tb=short`  
**Exit code:** 0

Desglose por módulo:
| Módulo | Tests |
|---|---|
| test_auth.py | 11 PASS |
| test_comparison.py | 12 PASS |
| test_evaluation.py | 18 PASS |
| test_llm.py | 19 PASS |
| test_metrics.py | 4 PASS |
| test_priority.py | 14 PASS |
| test_regression.py | 14 PASS |
| test_tickets.py | 19 PASS |

---

## 8. Métricas de Referencia vs Metas

| Meta | Valor objetivo | Resultado real |
|---|---|---|
| Latencia media | ≤ 10 s | ~2.3-3.0 s ✓ |
| JSON válido | ≥ 95% | 100% (2/2 llamadas) |
| Costo por ticket | ≤ 3 CLP | ~0.11 CLP ✓ |
| Revisión humana | 100% | 100% (forzado) ✓ |
| Acciones autónomas | 0 | 0 ✓ |

*Nota: 2 llamadas no son muestra estadística. Metas serán evaluadas formalmente en Sprint 3/4 con los 50 tickets de evaluación (tras validación humana de etiquetas).*

---

## 9. Veredicto

**VALIDADO_REAL** — La integración con `gemini-3.1-flash-lite` funciona correctamente:
- Llamadas reales al modelo objetivo del documento académico
- Respuestas JSON válidas, parseadas y validadas con Pydantic
- Prioridad calculada exclusivamente por la matriz determinista del backend
- Supervisión humana obligatoria garantizada (`requires_human_review: True`)
- Sin pérdida de tickets ante falla del LLM
- Sin acciones autónomas
- 111/111 tests de regresión PASSED

**Pendiente:** Evaluación formal de los 50 tickets (requiere validación humana de etiquetas de referencia — ver PENDIENTES_HUMANOS.md)
