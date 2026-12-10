# Estado del Proyecto EVA3

**Fecha:** 2026-12-10 (UTC) / 2026-12-09 (Chile, UTC-3)
**Versión del sistema:** 1.9.0-comparacion-completa
**Tests backend:** 201/201 PASSED (+12 tests seguridad)
**Build frontend:** ✅ Sin errores TypeScript (96 módulos)

---

## Estado general

**🟢 COMPARACIÓN COMPLETA**

Comparación antes/después completa con línea base manual simulada. 7 gráficos PNG y 4 archivos CSV/JSON de comparación generados. Documentación académica actualizada en todos los archivos de cierre. LIMITACIÓN DOCUMENTADA: simulación manual realizada por Claude (mismo modelo que las etiquetas), métricas de accuracy manual circulares. Tiempos son estimaciones teóricas, no mediciones con humanos reales.

**Nuevos módulos de seguridad:**
- `detect_prompt_injection()` en `auto_classifier.py` (reglas deterministas, sin LLM)
- `check_budget_before_call()` y `BudgetExceededError` en `llm_service.py`
- `tests/test_security.py` — 12 tests de regresión

---

## Resultados de la evaluación real (Gemini gemini-3.1-flash-lite, 2026-12-10)

| Métrica | Resultado | Meta | Estado |
|---------|-----------|------|--------|
| Accuracy categoría (nominal) | 43/45 = **95.6%** | ≥ 90% | ✅ CUMPLIDA |
| Accuracy categoría (normaliz.) | 45/45 = **100%** | — | Nota* |
| Accuracy impacto | 33/45 = **73.3%** | — | Referencia |
| Accuracy urgencia | 37/45 = **82.2%** | — | Referencia |
| Accuracy prioridad | 30/45 = **66.7%** | ≥ 85% | ❌ NO CUMPLIDA |
| JSON válidos | 50/50 = **100%** | ≥ 95% | ✅ CUMPLIDA |
| Latencia media | **2313 ms** | ≤ 10000 ms | ✅ CUMPLIDA |
| Latencia P95 | **2603 ms** | — | Referencia |
| Macro F1 categoría | **1.0000** | — | (categorías normalizadas) |
| Macro F1 prioridad | **0.5749** | — | Referencia |
| Costo efectivo | **$0** (Free Tier) | — | ✅ |
| Costo equiv. paid tier | **23.20 CLP** / 50 tickets = 0.46 CLP/ticket | ≤ 3 CLP | ✅ |

*Los 2 "fallos" nominales de categoría son normalización de mayúsculas ("Hardware" vs "hardware") en etiquetas de referencia, no errores del modelo.

**Nota etiquetas:** Revisadas por IA (claude-sonnet-4-6). NO validadas por humanos.

---

## Errores de prioridad — resumen

- **15 errores** en 45 tickets evaluables (33.3%)
- 8 por impacto incorrecto | 4 por urgencia incorrecta | 3 por ambos
- 11 sobreestimaciones | 4 subestimaciones
- Tickets de riesgo (subestimación critica→alta): eval_020 (proyector), eval_024 (phishing)
- Causa sistémica: LLM sobreestima impacto de problemas individuales menores

---

## Motor de clasificación automática (inferido, 50 tickets)

| Acción | Tickets | % |
|--------|---------|---|
| auto_classified | 22 | 44% |
| escalate_tecnico | 23 | 46% |
| needs_info | 5 | 10% |

---

## Archivos de evidencia generados

```
docs/evidencias/sprint_05/
  fig01_cumplimiento_metas.png
  fig02_accuracy_por_categoria.png
  fig03_distribucion_latencias.png
  fig04_accuracy_dimensiones.png
  fig05_causas_errores_prioridad.png
  fig06_distribucion_acciones.png
  eval_50_tickets_detalle.csv

ETAPA_3_RESULTADOS_FINALES.txt  (documento académico completo)
INFORME_AUDITORIA_FINAL.md
```

---

## Pendientes humanos

1. ⏳ Validar 50 etiquetas en http://localhost:5173/validation
2. ⏳ Decidir eval_015 (impacto bajo vs medio)
3. ⏳ Congelar dataset tras validación
4. ⏳ Medición A/B manual (muestra 15–20 tickets)
5. ⏳ Grabar video demostración (15 min/integrante)
6. ⏳ Preparar defensa (5 min/integrante)

---

## Historial de versiones

| Versión | Fecha | Descripción |
|---------|-------|-------------|
| 1.0.0 | 2026-12-09 | Sprint 1: base sin IA |
| 1.2.0 | 2026-12-09 | Sprint 2: integración Gemini |
| 1.4.0 | 2026-12-09 | Sprints 3-4: evaluación experimental, validación |
| 1.6.0 | 2026-12-09 | Sprint 5: motor automático, evaluación 50 tickets |
| 1.7.0 | 2026-12-10 | Cierre técnico: auditoría, gráficos, documentación |
