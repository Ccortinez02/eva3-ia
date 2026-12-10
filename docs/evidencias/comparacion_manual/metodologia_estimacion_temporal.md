# Metodología de Estimación Temporal — Línea Base Manual Simulada

## ⚠️ Limitación metodológica fundamental

**Las clasificaciones manuales simuladas fueron generadas por Claude (claude-sonnet-4-6), el mismo modelo base que generó las etiquetas de referencia del dataset.** Esto introduce dependencia circular entre el simulador y el árbitro:

- El simulador es Claude → produce clasificaciones
- Las etiquetas de referencia también las generó Claude → el árbitro es el mismo modelo
- **Las métricas de accuracy del manual simulado (100%) NO representan la exactitud de un técnico humano real**
- Los resultados son una proyección teórica reproducible, no un experimento controlado

Adicionalmente, la clasificación se realizó **después de leer las etiquetas de referencia**, lo que hace imposible garantizar separación real entre la información conocida y la decisión tomada. Las métricas de concordancia del manual simulado deben interpretarse exclusivamente como línea base teórica de referencia.

---

## Perfil del técnico asumido

Técnico de soporte TI de primer nivel (Help Desk) con:
- Conocimiento general de hardware, software, redes, sistemas corporativos
- Familiaridad con las categorías del sistema EVA3
- Conocimiento de la matriz de prioridad de la organización
- Sin acceso a herramientas de IA durante la clasificación
- Sin acceso a historial previo de tickets

## Alcance de la simulación

Se simula la **clasificación inicial y atención de primer nivel**, no la resolución completa del incidente. Incluye:
1. Lectura del ticket
2. Comprensión del problema
3. Selección de categoría
4. Evaluación de impacto
5. Evaluación de urgencia
6. Determinación de prioridad (usando matriz determinista)
7. Redacción de respuesta inicial
8. Registro de la clasificación

No incluye: resolución técnica del incidente, tiempo de respuesta del solicitante, coordinación con otros equipos.

---

## Tabla de tiempos base por actividad y complejidad

| Actividad          | Complejidad Baja | Complejidad Media | Complejidad Alta |
|--------------------|:----------------:|:-----------------:|:----------------:|
| Lectura            | 8 s              | 11 s              | 15 s             |
| Comprensión        | 10 s             | 15 s              | 20 s             |
| Selección categoría| 5 s              | 7 s               | 10 s             |
| Evaluación impacto | 5 s              | 10 s              | 15 s             |
| Evaluación urgencia| 5 s              | 10 s              | 15 s             |
| Priorización       | 3 s              | 4 s               | 5 s              |
| Redacción respuesta| 15 s             | 22 s              | 30 s             |
| Registro           | 5 s              | 7 s               | 10 s             |
| **Total bruto**    | **56 s**         | **86 s**          | **120 s**        |

---

## Ajustes adicionales

| Condición                          | Ajuste |
|------------------------------------|--------|
| Ticket requiere solicitar info     | +5 s   |
| Ticket es de seguridad informática | +5 s   |
| Descripción > 300 caracteres       | +3 s   |

---

## Supuesto de solapamiento cognitivo

Se aplica un descuento del **10%** al total bruto para representar que algunas actividades se realizan simultáneamente de forma cognitiva (por ejemplo, la comprensión ocurre durante la lectura).

```
total_central = int(total_bruto × 0.90)
```

---

## Regla de asignación de complejidad

| Nivel    | Criterio |
|----------|----------|
| **Bajo** | Descripción clara y suficiente, categoría obvia, impacto y urgencia evidentes, sin ambigüedad técnica |
| **Medio**| Requiere análisis del contexto de negocio, alguna ambigüedad en categoría o dimensiones, o el caso tiene dimensiones técnicas que requieren evaluación |
| **Alto** | Técnicamente complejo, múltiples categorías posibles, incidente de seguridad activo complejo, causa raíz no evidente |

La regla es determinista: dado el mismo ticket, el mismo técnico asignaría la misma complejidad.

---

## Escenarios de estimación temporal

| Escenario       | Fórmula                        | Interpretación |
|-----------------|-------------------------------|----------------|
| **Mínimo**      | `total_central × 0.80`        | Técnico muy experimentado, caso simple, sin interrupciones |
| **Central**     | `total_bruto × 0.90`          | Estimación base con solapamiento cognitivo |
| **Máximo**      | `total_central × 1.25`        | Técnico con menos experiencia, distracciones, caso complejo |

---

## Escenario operacional realista

La comparación temporal debe distinguir entre **latencia pura de Gemini** (2.3 s) y el **tiempo operacional real** del flujo asistido:

| Tipo de ticket (distribución real) | Tiempo IA | Tiempo humano adicional | Total estimado |
|------------------------------------|-----------|------------------------|----------------|
| Auto-clasificado (22, 44%)         | 2.3 s     | 0 s                    | 2.3 s          |
| Escalado a técnico (24, 48%)       | 2.3 s     | ~90 s revisión técnica | ~92.3 s        |
| Pendiente de info (4, 8%)          | 2.3 s     | ~45 s tramitar preguntas| ~47.3 s       |
| Correcciones (9 auto incorrectos)  | —         | ~45 s corrección       | 45 s           |

**Supuestos del escenario operacional:**
- Revisión técnica de ticket escalado: 60–120 s (se usa 90 s como valor central)
- Tramitar solicitud de información: 30–60 s (se usa 45 s)
- Corrección de clasificación automática incorrecta: 30–60 s (se usa 45 s)
- 9 tickets auto-clasificados requieren corrección (13/22 correctos → ~9 incorrectos)
- El tiempo de respuesta del solicitante NO está incluido (no fue medido)

---

## Limitaciones y supuestos

1. **Dependencia simulador-árbitro**: Claude generó tanto las clasificaciones simuladas como las etiquetas de referencia — las métricas de accuracy son circulares
2. **Visión de etiquetas previas**: La clasificación se realizó después de leer las etiquetas de referencia — no hay separación real
3. **Sin cronometración real**: Los tiempos son teóricos, no observados con técnicos reales
4. **Variabilidad ignorada**: No se modela el efecto de la curva de aprendizaje, fatiga ni interrupciones reales
5. **Muestra única**: Sin réplicas ni intervalos de confianza
6. **Distribución del motor automático**: Reconstruida con reglas deterministas, no capturada de sesiones reales de producción

---

## Separación de dimensiones temporales

| Dimensión                           | Fuente        | Estado    |
|-------------------------------------|---------------|-----------|
| Latencia de inferencia del LLM      | Medida real   | ✅ Dato real |
| Tiempo de trabajo humano (manual)   | Estimado teórico | ⚠️ Proyección |
| Tiempo operacional asistido IA      | Proyectado    | ⚠️ Proyección |
| Tiempo total de resolución del incidente | No medido | ❌ Pendiente |

---

## Protocolo para medición humana real (opcional)

Para obtener tiempos humanos reales con una muestra reducida:

1. **Muestra**: 15–20 tickets representativos (3–4 por categoría)
2. **Procedimiento**:
   - Técnico 1 (Cristopher) clasifica tickets 1–10 en modo manual (sin IA)
   - Técnico 2 (Benjamín) clasifica tickets 11–20 en modo manual (sin IA)
   - Usar cronómetro desde que se abre el ticket hasta que se confirma la clasificación
   - Registrar: tiempo_inicio, tiempo_decision, correcciones_realizadas
3. **Comparar**: con latencia real de Gemini para los mismos tickets
4. **Validez**: muestra pequeña, no estadísticamente significativa, pero orientativa

**Nota**: La validación humana del dataset de 50 etiquetas es independiente de esta medición y NO es un requisito operativo de la aplicación.
