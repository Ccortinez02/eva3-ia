# Cambios Metodológicos — EVA3

**Versión:** 1.6.0  
**Fecha:** 2026-12-09  
**Autores:** Cristopher Cortinez, Benjamin Muñoz — INACAP

---

## Diseño anterior (Sprint 1–5)

Supervisión humana obligatoria para CADA clasificación de ticket.  
Todo ticket requería aprobación de un técnico antes de quedar clasificado.  
Flujo: ticket creado → "recibido" → técnico analiza → clasifica manualmente → "clasificado".

## Nuevo diseño (Sprint 5+)

Supervisión basada en excepciones y nivel de riesgo:

| Caso | Condición | Resultado | Estado ticket |
|------|-----------|-----------|---------------|
| A | Gemini clasifica con confianza suficiente, no es crítico/seguridad | Clasificación automática | `clasificado` |
| B | Gemini detecta información insuficiente (impacto/urgencia desconocidos) | Solicitar aclaración al solicitante | `pendiente_informacion` |
| C | Confianza baja del modelo | Derivar a técnico para revisión | `en_revision` |
| D | Categoría Seguridad informática O prioridad crítica | Escalamiento obligatorio a técnico | `en_revision` |
| E | LLM no disponible (circuit breaker, error de red, sin API key) | Modo manual — técnico clasifica | `recibido` |

**El técnico siempre puede revisar/corregir cualquier clasificación, independiente del caso.**

---

## Justificación del cambio

1. **Eficiencia operativa:** Los tickets con categoría y contexto claros no requieren revisión humana para quedar bien clasificados.
2. **Focalización del esfuerzo:** Los técnicos se concentran en casos complejos, ambiguos o de alto riesgo.
3. **Respuesta más rápida:** El solicitante recibe una clasificación preliminar inmediata en lugar de esperar revisión manual.
4. **Consistencia:** El módulo de evaluación experimental permanece SEPARADO del flujo productivo.

---

## Invariantes que no cambian

- **Prioridad SIEMPRE calculada en backend:** La función `calculate_priority(impacto, urgencia)` es la única fuente de verdad. El campo `prioridad_sugerida` del LLM se ignora explícitamente.
- **LLM nunca ejecuta acciones:** No cierra tickets, no envía respuestas, no modifica permisos, no llama a herramientas externas.
- **Historial completo:** Toda acción (automática o manual) queda registrada en `decision_history` con actor, campo, valor anterior/nuevo y motivo.
- **Revisión humana disponible siempre:** El técnico puede corregir cualquier clasificación en cualquier momento.
- **Revisión humana obligatoria:** Seguridad informática y prioridad crítica siempre van a técnico.
- **Circuit breaker activo:** Tras 3 fallos consecutivos del LLM, el sistema cae a modo manual automáticamente.
- **Filtro PII:** Todo texto pasa por `filter_pii()` antes de enviarse a Gemini.

---

## Riesgos adicionales introducidos

| Riesgo | Mitigación |
|--------|------------|
| Clasificación automática incorrecta sin revisión inmediata | Técnico puede corregir en cualquier momento; historial preservado |
| Dependencia de disponibilidad de Gemini | Circuit breaker + modo manual como fallback |
| Categoría mal detectada por el modelo | Escalamiento en casos de baja confianza |
| Volumen de tokens aumentado | El costo sigue siendo $0 (Free Tier). Monitorizado en `/api/metrics` |

---

## Cambios en métricas operacionales

Nuevas métricas disponibles en `/api/metrics`:

```json
"operational": {
  "auto_classified": {"count": N, "pct": 0.NN},
  "needs_info": {"count": N, "pct": 0.NN},
  "escalated_tecnico": {"count": N, "pct": 0.NN},
  "manual_fallback": {"count": N, "pct": 0.NN},
  "corrected_after_auto": {"count": N, "pct": 0.NN},
  "avg_auto_latency_ms": NNN.N
}
```

Meta a monitorear:
- `corrected_after_auto < 0.15` (≤ 15% de correcciones sobre clasificaciones automáticas)
- `avg_auto_latency_ms < 10000` (< 10 s por clasificación automática)

---

## Evaluación automatizada de los 50 tickets

Se implementó `backend/evaluation/auto_eval.py` que ejecuta Gemini contra los 50 tickets del dataset de evaluación y compara con las etiquetas propuestas.

### Limitaciones documentadas

- **Etiquetas de referencia**: generadas y revisadas por IA (claude-sonnet-4-6), NO validadas por humanos.
- **Procedencia documentada** en cada registro de `evaluacion_50_revisado.json` (`aprobado_por_humanos: false`).
- **La evaluación mide exactitud contra etiquetas propuestas por IA**, no contra etiquetas humanas.
- Las mediciones del escenario A/B con evaluadores humanos (Cristopher/Benjamin) quedan como pendiente opcional.

### Metas objetivo (referencia)

| Métrica | Meta | Denominador |
|---------|------|-------------|
| Accuracy categoría | ≥ 90% | 45 tickets evaluables |
| Accuracy prioridad | ≥ 85% | 45 tickets evaluables |
| JSON válidos | ≥ 95% | 50 tickets |
| Latencia media | ≤ 10 s | 50 tickets |

Los 5 tickets con estado `INFORMACION_INSUFICIENTE` se excluyen del cálculo de exactitud.

---

## Nuevos endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/tickets/{id}/classification-result` | Estado de clasificación de un ticket |
| `POST` | `/api/tickets/{id}/add-info` | Solicitante añade información adicional (máx. 2 veces) |
| `POST` | `/api/results/run-auto-evaluation` | Ejecutar evaluación formal de 50 tickets (admin/supervisor) |

---

## Módulo de evaluación experimental (SEPARADO)

Los endpoints `/validation`, `/evaluation/manual`, `/evaluation/assisted`, `/experiment` son un módulo académico SEPARADO que no afecta el flujo productivo de tickets.

---

## Estado del dataset de evaluación

| Categoría | Cantidad |
|-----------|----------|
| CONSISTENTE (dos revisores IA coinciden) | 36 |
| AMBIGUO (dos revisores IA difieren) | 8 |
| INFORMACION_INSUFICIENTE (excluidos de accuracy) | 5 |
| CORRECCION_PROPUESTA | 1 |
| **Total** | **50** |

Revisores IA: claude-sonnet-4-6 (revisor_a y revisor_b).  
**Ningún ticket ha sido validado por humanos.**
