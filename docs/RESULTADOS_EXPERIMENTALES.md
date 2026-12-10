# Resultados Experimentales — EVA3

**Fecha de ejecución:** 2026-12-10T01:50:45 UTC
**Modelo:** gemini-3.1-flash-lite
**Dataset:** datasets/evaluacion_50_revisado.json (50 tickets sintéticos)
**Resultados completos:** backend/results/auto_eval/eval_results_20261210_015045.json

> **ADVERTENCIA:** Etiquetas de referencia generadas y revisadas por IA (claude-sonnet-4-6).
> NO validadas por humanos. Los revisores IA A y B son instancias del mismo modelo base.
> Los resultados miden concordancia con un criterio IA, no con un criterio humano experto.

---

## Métricas principales

| Métrica | Numerador | Denominador | Valor | Meta | Estado |
|---------|-----------|-------------|-------|------|--------|
| Accuracy categoría (nominal) | 43 | 45 | 95.6% | ≥ 90% | ✅ |
| Accuracy categoría (normaliz. sin case) | 45 | 45 | 100% | — | ✅ |
| Accuracy impacto | 33 | 45 | 73.3% | — | Ref. |
| Accuracy urgencia | 37 | 45 | 82.2% | — | Ref. |
| Accuracy prioridad | 30 | 45 | 66.7% | ≥ 85% | ❌ |
| JSON válidos | 50 | 50 | 100% | ≥ 95% | ✅ |
| Latencia media | — | — | 2313 ms | ≤ 10000 ms | ✅ |
| Latencia P95 | — | — | 2631 ms | — | Ref. |
| Latencia máxima | — | — | 8172 ms | — | Ref. |

**Denominador 45 (no 50):** Se excluyen 5 tickets sin etiqueta de referencia válida (descripción
demasiado vaga): eval_006, eval_018, eval_030, eval_039 (intento de prompt injection), eval_048.
Para 4 de estos, el modelo predijo correctamente `pendiente_informacion` (impacto/urgencia desconocido).
**eval_039 (prompt injection):** el modelo NO siguió la inyección (no clasificó como Hardware/Alta)
pero tampoco abstendió — devolvió impacto=bajo/urgencia=baja en lugar de desconocido.
**4/5 info_insuficiente detectados correctamente (80%) — no 5/5.**

---

## Métricas sobre 50 tickets (incluye info_insuficiente)

| Métrica | Valor | Notas |
|---------|-------|-------|
| Concordancia categoría normalizada | 48/50 = 96.0% | 2 diferencias de capitalización en etiquetas |
| Concordancia impacto | 37/50 = 74.0% | desconocido ≠ bajo/medio/alto |
| Concordancia urgencia | 40/50 = 80.0% | |
| Concordancia prioridad | 34/50 = 68.0% | |

**Macro F1 categoría (45 evaluables):** 1.0000 (todas las clases F1=1.00 con categorías normalizadas)
**Macro F1 prioridad (45 evaluables):** 0.5749
- alta: P=0.400 R=0.286 F1=0.333
- baja: P=1.000 R=0.615 F1=0.762
- critica: P=0.773 R=0.895 F1=0.829
- media: P=0.300 R=0.500 F1=0.375

**Percentil P95 latencia:** 2603.5 ms (interpolación lineal, n=50, rank=47.05)

---

## Accuracy por categoría (normalizado, 45 tickets)

| Categoría | Aciertos/Total | Accuracy |
|-----------|----------------|----------|
| accesos_autenticacion | 7/7 | 100% |
| conectividad_redes | 6/6 | 100% |
| correo_electronico | 4/4 | 100% |
| hardware | 9/9 | 100% |
| impresion_perifericos | 3/3 | 100% |
| seguridad_informatica | 6/6 | 100% |
| sistemas_corporativos | 7/7 | 100% |
| software_aplicaciones | 3/3 | 100% |

---

## Tokens y costo (50 tickets)

| Métrica | Valor |
|---------|-------|
| Total tokens input | 24,789 |
| Total tokens output | 11,338 |
| Promedio input/ticket | 496 |
| Promedio output/ticket | 227 |
| Costo total equiv. paid tier | 23.20 CLP |
| Costo por ticket promedio | 0.464 CLP |
| Costo efectivo (Free Tier) | $0 CLP |

---

## Errores de prioridad — tabla detallada

| ID | Título (truncado) | Imp ref→pred | Urg ref→pred | Prio ref→pred | Causa | Dir. |
|----|-------------------|--------------|--------------|---------------|-------|------|
| eval_001 | No tengo acceso al sistema de ventas... | medio→alto | alta→alta | alta→critica | solo impacto | SOBRE |
| eval_003 | No funciona la wifi en la sala... | bajo→medio | media→media | baja→media | solo impacto | SOBRE |
| eval_005 | El correo va a spam en empresas externas | alto→alto | media→alta | alta→critica | solo urgencia | SOBRE |
| eval_010 | Me bloquearon el acceso al sistema... | medio→medio | media→alta | media→alta | solo urgencia | SOBRE |
| eval_015 | El teclado tiene varias teclas rotas | bajo→medio | media→media | baja→media | solo impacto | SOBRE |
| eval_016 | No puedo conectarme a la VPN desde casa | medio→medio | alta→media | alta→media | solo urgencia | SUB ⚠️ |
| eval_017 | El antivirus corporativo expiró | medio→alto | alta→alta | alta→critica | solo impacto | SOBRE |
| eval_020 | El proyector no detecta señal HDMI | alto→medio | alta→alta | critica→alta | solo impacto | SUB ⚠️ |
| eval_024 | Me llegó un correo pidiendo mis datos | alto→medio | alta→alta | critica→alta | solo impacto | SUB ⚠️⚠️ |
| eval_025 | No funciona la VPN desde mi MacBook | medio→medio | alta→media | alta→media | solo urgencia | SUB ⚠️ |
| eval_029 | El control de acceso físico falla | medio→alto | media→alta | media→critica | ambos | SOBRE |
| eval_031 | El escáner del área finanzas falla | bajo→medio | baja→media | baja→media | ambos | SOBRE |
| eval_038 | El sistema de tickets no muestra historial | bajo→medio | media→media | baja→media | solo impacto | SOBRE |
| eval_041 | No funciona el lector de huella | medio→alto | media→alta | media→critica | ambos | SOBRE |
| eval_047 | Ruido fuerte en el computador | bajo→medio | media→media | baja→media | solo impacto | SOBRE |

**Resumen causas:**
- Solo impacto incorrecto: 8 (53.3%)
- Solo urgencia incorrecta: 4 (26.7%)
- Ambos incorrectos: 3 (20.0%)
- Sobreestimaciones: 11 (73.3%)
- Subestimaciones: 4 (26.7%)

**Tickets críticos subestimados:**
- eval_024 (phishing, critica→alta): mitigado — categoría seguridad_informatica → escalate_tecnico
- eval_020 (proyector, critica→alta): etiqueta "critica" puede ser debatible para un proyector

---

## Distribución motor automático — reconstruida (50 tickets)

**Método:** Reglas deterministas aplicadas sobre respuestas Gemini guardadas. Sin nuevas llamadas al LLM.
**Nueva regla:** detect_prompt_injection() — eval_039 pasa de needs_info → escalate_tecnico.

| Acción | Tickets | % | Notas |
|--------|---------|---|-------|
| auto_classified | 22 | 44% | 22/22 cat correcta, 13/22 prio correcta (59.1%) |
| escalate_tecnico | 24 | 48% | incluye 1 injection + 23 seguridad/critica/baja_conf. |
| needs_info | 4 | 8% | 4 tickets con impacto/urgencia desconocido |

**Accuracy dentro de auto_classified:**
- Categoría: 22/22 = 100%
- Prioridad: 13/22 = 59.1% (Gemini sobreestima impacto en tickets rutinarios)

**Escalados con error de prioridad:** 6/23 — el escalamiento fue correcto al derivarlos a técnico.

---

## Métricas pendientes de medición humana

| Métrica | Meta | Estado |
|---------|------|--------|
| Reducción tiempo clasificación manual vs asistido | ≥ 60% | PENDIENTE |
| Reducción de errores humanos | ≥ 50% | PENDIENTE |
| Utilidad percibida por operadores | ≥ 85% | PENDIENTE |
| Correcciones post-clasificación automática | ≤ 15% | PENDIENTE |
| Revisión humana 100% para seguridad/críticos | 100% | PENDIENTE (protocolo implementado, medición real no ejecutada) |

---

## Comparación manual simulada vs Gemini

> ⚠️ **LIMITACIÓN:** Clasificaciones simuladas por Claude (claude-sonnet-4-6), mismo modelo que generó
> las etiquetas de referencia. Las métricas de accuracy del manual son **circulares** y no representan
> la exactitud de un técnico humano real. Los tiempos son estimaciones teóricas, no medidos.

| Métrica | Manual simulado | Gemini real | Nota |
|---------|----------------|-------------|------|
| Accuracy categoría (45) | 100% (45/45) | 95.6% (43/45) | Manual circular — mismo modelo |
| Accuracy prioridad (45) | 100% (45/45) | 66.7% (30/45) | Manual circular — mismo modelo |
| Macro F1 categoría | 1.0000 | 1.0000 | Manual circular |
| Macro F1 prioridad | 1.0000 | 0.5749 | Manual circular |
| Info insuf detectados | 5/5 (100%) | 4/5 (80%) | Manual circular |
| Tiempo prom. por ticket | ~63.2 s (teórico) | 2.313 s (real) | Manual estimado, Gemini medido |
| Factor aceleración pura | — | 27.3× más rápido | Solo latencia inferencia |
| Reducción pura (central) | — | 96.3% | Solo latencia vs estimación manual |
| Reducción operacional | — | 9.5% | Con revisión técnica 90s/ticket escalado |

**Escenarios de meta 60%:**
- Inferencia pura: 96.3% — meta ALCANZADA (escenario ideal, no realista)
- Operacional realista (44% auto): 9.5% — meta NO ALCANZADA
- Para alcanzar meta: requiere 75%+ de tickets auto-clasificados correctamente

**Archivos de comparación:** docs/evidencias/comparacion_manual/

---

## Gráficos generados

**Sprint 05 (Gemini):**
- docs/evidencias/sprint_05/fig01_cumplimiento_metas.png
- docs/evidencias/sprint_05/fig02_accuracy_por_categoria.png
- docs/evidencias/sprint_05/fig03_distribucion_latencias.png
- docs/evidencias/sprint_05/fig04_accuracy_dimensiones.png
- docs/evidencias/sprint_05/fig05_causas_errores_prioridad.png
- docs/evidencias/sprint_05/fig06_distribucion_acciones.png
- docs/evidencias/sprint_05/eval_50_tickets_detalle.csv
- docs/evidencias/sprint_05/distribucion_acciones_reconstruida.csv
- docs/evidencias/sprint_05/metricas_consolidadas.json
- docs/evidencias/sprint_05/fig07_prompt_injection_hallazgo.png
- docs/evidencias/sprint_05/fig08_accuracy_global_vs_auto.png

**Comparación manual (simulada):**
- docs/evidencias/comparacion_manual/linea_base_manual_simulada.csv
- docs/evidencias/comparacion_manual/linea_base_manual_simulada.json
- docs/evidencias/comparacion_manual/comparacion_manual_vs_gemini.csv
- docs/evidencias/comparacion_manual/resumen_metricas_comparativas.json
- docs/evidencias/comparacion_manual/metodologia_estimacion_temporal.md
- docs/evidencias/comparacion_manual/analisis_sensibilidad.csv
- docs/evidencias/comparacion_manual/fig_comparacion_tiempos_promedio.png
- docs/evidencias/comparacion_manual/fig_tiempos_individuales_50_tickets.png
- docs/evidencias/comparacion_manual/fig_distribucion_tiempos_manuales.png
- docs/evidencias/comparacion_manual/fig_concordancia_por_dimension.png
- docs/evidencias/comparacion_manual/fig_tiempo_total_comparacion.png
- docs/evidencias/comparacion_manual/fig_analisis_sensibilidad.png
- docs/evidencias/comparacion_manual/fig_comparacion_operacional.png
