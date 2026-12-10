# Matriz de Cumplimiento — EVA3

**Fecha de auditoría:** 2026-12-10
**Fuente de metas:** CLAUDE.md sección "Métricas y evaluación"

> Las metas marcadas PENDIENTE no han sido medidas. No se declaran cumplidas ni incumplidas.
> Las metas marcadas ❌ fueron medidas y no se alcanzaron — se reportan honestamente.

---

## Métricas técnicas del LLM (medidas)

| Meta | Valor Obtenido | Estado |
|------|----------------|--------|
| Exactitud categoría ≥ 90% | 95.6% (43/45) nominal / 100% normaliz. | ✅ CUMPLIDA |
| Exactitud prioridad ≥ 85% | 66.7% (30/45) | ❌ NO CUMPLIDA |
| Validez JSON ≥ 95% | 100% (50/50) | ✅ CUMPLIDA |
| Latencia media ≤ 10 s | 2.3 s (2313 ms) | ✅ CUMPLIDA |
| Costo ≤ 3 CLP/ticket | 0.46 CLP/ticket equiv. / $0 efectivo | ✅ CUMPLIDA |

---

## Métricas operacionales (requieren producción real)

| Meta | Valor Obtenido | Estado |
|------|----------------|--------|
| Reducción tiempo clasificación ≥ 60% | — | PENDIENTE medición A/B |
| Reducción errores ≥ 50% | — | PENDIENTE medición A/B |
| Utilidad percibida ≥ 85% | — | PENDIENTE medición A/B |
| Correcciones post-auto ≤ 15% | — | PENDIENTE (sistema productivo con usuarios) |
| Revisión humana 100% seguridad/críticos | Protocolo implementado (Caso D) | ✅ IMPLEMENTADO / Medición PENDIENTE |

---

## Métricas de confiabilidad

| Meta | Valor Obtenido | Estado |
|------|----------------|--------|
| Disponibilidad ≥ 95% | No medida en producción | PENDIENTE |
| Consistencia ≥ 95% | PO-10 parcial: pares similares consistent. en cat. | PARCIAL (ver PO-10) |
| Cero pérdida por fallas IA | PO-11 OK — circuit breaker + modo manual | ✅ IMPLEMENTADO |
| Cero acciones autónomas LLM | PO-15 OK — solo AIAnalysis, no cierra tickets | ✅ VERIFICADO |

---

## Métricas del dataset experimental

| Meta | Valor Obtenido | Estado |
|------|----------------|--------|
| 50 tickets evaluación congelados | 50 tickets en evaluacion_50_revisado.json | ✅ |
| 10 tickets de ajuste separados | ajuste_10.json | ✅ |
| 15 pruebas operativas | pruebas_operativas_15.json | ✅ |
| Etiquetas de referencia ocultas al operador/modelo | Etiquetas solo en datasets/, no en frontend | ✅ |
| No modificar dataset para mejorar métricas | No modificadas | ✅ VERIFICADO |
| Sin etiquetas → no calcular exactitud | 5 tickets info_insuf excluidos de accuracy | ✅ |

---

## Controles de seguridad

| Requisito | Estado |
|-----------|--------|
| Prioridad siempre en backend (no desde LLM) | ✅ VERIFICADO |
| Consultas parametrizadas (no SQLi) | ✅ |
| Escape de salida (no XSS) | ✅ |
| CORS restringido | ✅ |
| Contraseñas con hash seguro | ✅ bcrypt |
| Secretos no en logs/frontend/commits | ✅ .env excluido |
| PII filtrado antes del LLM | ✅ |
| Sin datos reales de usuarios | ✅ solo datos sintéticos |
| Detección de prompt injection (determinista, sin LLM) | ✅ IMPLEMENTADO (auto_classifier.py) |
| Control presupuestario (bloqueo a 100% límite API) | ✅ IMPLEMENTADO (llm_service.py) |

**Hallazgo eval_039:** Gemini resistió la inyección (no siguió instrucciones) pero no abstendió.
Mitigación: `detect_prompt_injection()` en backend escala el ticket sin llamar al LLM.

---

## Presupuesto

| Meta | Valor Obtenido | Estado |
|------|----------------|--------|
| Presupuesto total ≤ 5000 CLP | $0 efectivo (Free Tier) | ✅ |
| Presupuesto API ≤ 2000 CLP | 23.20 CLP equiv. (50 tickets) | ✅ |
| Costo ≤ 3 CLP/ticket | 0.464 CLP/ticket equiv. | ✅ |

---

## Veredicto global

**CONDICIONAL**

Metas críticas cumplidas: categoría, JSON, latencia, costo, seguridad, cero acciones autónomas.

Metas no cumplidas:
- Accuracy prioridad: 66.7% < 85% (medida, reportada honestamente)

Metas no medidas (requieren intervención humana):
- Reducción tiempo clasificación (A/B pendiente)
- Reducción de errores humanos (A/B pendiente)
- Utilidad percibida por operadores (A/B pendiente)
- Disponibilidad en producción real

El sistema es funcional, seguro y cumple las metas técnicas principales.
La meta de prioridad no alcanzada es mejorable mediante prompt engineering
(ver ETAPA_3_RESULTADOS_FINALES.txt sección Limitaciones).
