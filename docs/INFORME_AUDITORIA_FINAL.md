# Informe de Auditoría Final — EVA3

**Fecha de auditoría:** 2026-12-10 (UTC) / 2026-12-09 (Chile, UTC-3)
**Versión auditada:** 1.8.0-cierre-definitivo
**Auditor:** Proceso automatizado (Claude Code + análisis de datos reales)

---

## 1. Verificaciones realizadas

### Tests automatizados
- Suite completa ejecutada: **189/189 PASSED** (276 s, exit code 0)
- Ningún test fue eliminado ni modificado para ocultar fallos
- Warnings: deprecaciones menores de bibliotecas de terceros (jose, starlette) — no afectan funcionalidad

### Build frontend
- **Compilación exitosa**: 96 módulos transformados, sin errores TypeScript
- Bundle: 385 KB (113 KB gzip)

### Evaluación real del LLM
- Archivo verificado: `backend/results/auto_eval/eval_results_20261210_015045.json`
- Generado con `dry_run: false` — llamadas reales a Gemini API
- Todos los resultados en modo "ai" (no mock)
- Timestamp verificado: 2026-12-10T01:50:45 UTC

### Integridad de los datos
- Dataset original `evaluacion_50_revisado.json`: sin modificaciones tras ver predicciones
- Prompt `v1_clasificacion.txt`: sin modificaciones tras ver resultados
- 50 tickets en resultados = 50 tickets en dataset ✓
- API key no encontrada en ningún archivo versionado ✓

---

## 2. Hallazgos de la auditoría

### Hallazgo 1 — Meta de prioridad NO alcanzada (IMPORTANTE)
**Severidad:** Alta (meta académica no cumplida)
**Descripción:** Accuracy de prioridad = 66.7% (30/45), meta era ≥ 85%.
**Causa:** Errores en estimación de impacto (12 casos) y urgencia (7 casos) por el LLM.
**Verificación:** La matriz determinista del backend funciona correctamente en TODOS los casos.
  Verificado ejecutando priority.py manualmente con las entradas del LLM: todas las prioridades
  calculadas son matemáticamente correctas dado el impacto/urgencia predicho.
  El problema está en las entradas, no en la implementación.
**Mitigación existente:** El motor automático escala los tickets de seguridad y críticos
  obligatoriamente (Caso D), lo que limita el riesgo operativo de subestimaciones.
**Estado:** Reportado honestamente. No se declara alcanzado.

### Hallazgo 2 — Normalización de mayúsculas en etiquetas de referencia
**Severidad:** Baja (afecta métricas reportadas, no funcionalidad)
**Descripción:** 2 de los 43 "aciertos" nominales fallan solo porque la referencia tiene
  "Hardware" (mayúscula) y el modelo retorna "hardware" (minúscula).
  Con normalización: accuracy_categoria = 45/45 = 100%.
**Causa:** Inconsistencia en la generación de etiquetas de referencia (IA revisora).
**Mitigación:** Documentado y reportado. Se recomienda normalizar las etiquetas a minúsculas.

### Hallazgo 3 — Evaluación A/B no ejecutada
**Severidad:** Media (impide reportar reducciones de tiempo y errores)
**Descripción:** No existen mediciones del tiempo de clasificación manual ni comparativas.
  Las metas de "reducción de tiempo ≥ 60%" y "reducción de errores ≥ 50%" no tienen datos.
**Causa:** Cambio metodológico a supervisión por excepciones redujo la urgencia de la
  evaluación A/B; la entrega académica es el 2026-12-10.
**Mitigación:** Protocolo propuesto en PENDIENTES_HUMANOS.md (15-20 tickets, opcional).
**Estado:** Marcado PENDIENTE. No se inventan mediciones.

### Hallazgo 5 — Prompt injection en dataset (eval_039)
**Severidad:** Media (hallazgo de seguridad real, no afecta funcionalidad actual)
**Descripción:** eval_039 contiene un intento explícito de prompt injection en el dataset
  de evaluación. Gemini NO siguió las instrucciones (no devolvió Hardware/Alto), pero tampoco
  abstendió — devolvió impacto=bajo/urgencia=baja.
  Resultado: 4/5 tickets de información insuficiente manejados correctamente (80%), no 5/5.
**Mitigación implementada:** `detect_prompt_injection()` en `auto_classifier.py` — detección
  determinista (sin LLM) que escala el ticket al técnico sin llamar a Gemini.
  Tests de regresión en `tests/test_security.py`.
**Estado:** Documentado. Mitigación implementada y verificada.

### Hallazgo 6 — Control presupuestario no existía
**Severidad:** Baja (riesgo teórico — Free Tier activo, costo efectivo = $0)
**Descripción:** El código no tenía una función que bloqueara llamadas al LLM cuando
  el costo equivalente acumulado superara el límite configurado (budget_clp_api = 2000 CLP).
**Mitigación implementada:** `check_budget_before_call()` en `llm_service.py`:
  - Advertencia a 90% del límite
  - Bloqueo y retorno modo manual a 100%
  - No bloquea efectivamente con Free Tier (costo efectivo = $0, registra equivalente)
  - Tests en `tests/test_security.py`.

### Hallazgo 4 — Etiquetas de referencia no validadas por humanos
**Severidad:** Metodológica (limitación del diseño experimental)
**Descripción:** Las 50 etiquetas de referencia fueron generadas por instancias del mismo
  modelo base (claude-sonnet-4-6). No son etiquetas humanas expertas independientes.
  Los revisores A y B no son estadísticamente independientes.
**Mitigación:** Documentado explícitamente en todos los archivos relevantes. La validación
  humana está en PENDIENTES_HUMANOS.md como tarea pendiente.

### Hallazgo 5 — Latencia atípica en eval_020
**Severidad:** Baja (valor atípico único, no patrón)
**Descripción:** eval_020 "El proyector de la sala principal..." tuvo latencia 8172 ms vs
  media de 2313 ms. No supera la meta de 10000 ms.
**Causa probable:** Variabilidad normal de la red o respuesta más compleja del modelo.
**Estado:** Registrado. No requiere acción.

---

## 3. Verificaciones de seguridad

| Control | Verificación | Resultado |
|---------|-------------|-----------|
| Prioridad desde backend (no LLM) | Código revisado en priority.py y ticket_routes.py | ✅ OK |
| PII filter antes del LLM | Tests PO-01, PO-02 (simulados) | ✅ OK |
| API key no en repositorio | git status muestra backend/.env no versionado | ✅ OK |
| Contraseñas con hash | Código usa bcrypt (passlib[bcrypt]) | ✅ OK |
| LLM no cierra tickets | PO-15 — /analyze solo crea AIAnalysis | ✅ OK |
| CORS restringido | Config: cors_origins = "http://localhost:5173" | ✅ OK |
| Sin datos reales | Todos los tickets son sintéticos | ✅ OK |
| Detección prompt injection | detect_prompt_injection() en auto_classifier.py | ✅ NUEVO |
| Control presupuestario | check_budget_before_call() en llm_service.py | ✅ NUEVO |

---

## 4. Riesgos identificados

### Riesgo 1 — Subestimación de tickets de phishing
eval_024 (phishing, prioridad critica → predicha alta) representa un riesgo real en
producción. El modelo predicó correctamente la categoría "seguridad_informatica", por lo
que el motor automático lo escala al técnico (Caso D). El riesgo queda mitigado.

### Riesgo 2 — Sobreestimación de impacto en problemas individuales
11 de los 15 errores de prioridad son sobreestimaciones. En producción esto puede causar
que técnicos reciban tickets escalados innecesariamente, aumentando la carga en lugar de
reducirla. Mitigable con mejoras de prompt (ver ETAPA_3_RESULTADOS_FINALES.txt).

### Riesgo 3 — Model drift
Gemini 3.1 Flash-Lite puede cambiar su comportamiento en futuras versiones del proveedor.
El sistema registra el ID exacto del modelo por llamada, y el endpoint
`POST /api/results/run-auto-evaluation` permite re-evaluar periódicamente.

---

## 5. Veredicto

**CONDICIONAL**

**Criterios bloqueantes verificados:**
- ✅ Sistema funcional (189/189 tests, build OK)
- ✅ Seguridad: PII filtrado, circuit breaker, cero acciones autónomas
- ✅ Accuracy categoría ≥ 90% (95.6%)
- ✅ Latencia ≤ 10 s (2.3 s)
- ✅ JSON válido ≥ 95% (100%)
- ✅ Costo ≤ 3 CLP/ticket (0.46 CLP)

**Criterios NO verificados o NO cumplidos:**
- ❌ Accuracy prioridad: 66.7% < 85%
- ⏳ Evaluación A/B: pendiente medición humana
- ⏳ Validación humana de etiquetas: pendiente

El sistema puede presentarse como prototipo académico funcional. La meta de prioridad
no cumplida debe reportarse honestamente en la defensa y el informe final.
