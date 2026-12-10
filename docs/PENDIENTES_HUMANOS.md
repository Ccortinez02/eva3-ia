# Pendientes Humanos — EVA3

**Actualizado:** 2026-12-10 (UTC) / 2026-12-09 (Chile, UTC-3)

Estas son las acciones que requieren intervención humana y NO pueden ser automatizadas.
Ninguna de estas acciones ha sido realizada ni simulada.

---

## URGENTE — Antes de entregar (10 diciembre 2026)

### 1. Preparar y grabar video de demostración
- Duración: ~15 minutos por integrante
- Mostrar: login, creación de ticket, clasificación automática (Caso A), derivación técnico (Caso D), panel de métricas
- Capturar pantalla con backend corriendo (uvicorn) y frontend (npm run dev)
- Iniciar el sistema:
  ```bash
  # Terminal 1
  cd backend && source .venv/bin/activate && uvicorn main:app --reload
  # Terminal 2
  cd frontend && npm run dev
  ```
- Acceder en http://localhost:5173
- Usar cuentas: tecnico@demo.test / Demo1234! (técnico) | solicitante@demo.test / Demo1234! (solicitante)

### 2. Preparar defensa
- Duración: ~5 minutos por integrante
- Puntos clave:
  - Qué problema resuelve EVA3
  - Arquitectura (FastAPI + React + Gemini)
  - Resultados reales: 95.6% exactitud categoría, 66.7% prioridad (no cumplida), 2.3 s latencia
  - Por qué la prioridad no alcanzó la meta y qué se haría para mejorarla
  - Controles de seguridad: PII filter, circuit breaker, prioridad siempre en backend

---

## IMPORTANTE — Validación experimental

### 3. Validar las 50 etiquetas de referencia en /validation
**Por qué:** Las etiquetas actuales fueron generadas por IA, no por humanos.
Para validez experimental completa, ambos integrantes deben revisarlas.

**Pasos:**
1. Ir a http://localhost:5173/validation (login con supervisor@demo.test o cristopher@eva3.test)
2. Cristopher revisa y aprueba/rechaza cada ticket
3. Benjamin revisa de forma independiente
4. Resolver discrepancias entre ambos revisores

**Decisión pendiente (eval_015):**
Título: "El teclado de mi computador tiene varias teclas que no funcionan"
- Revisor A: impacto bajo (teclado reemplazable, usuario puede pedir uno de repuesto)
- Original + Revisor B: impacto medio
- Ambos resultan en prioridad baja con urgencia media
- Esta es la única discrepancia real entre revisores

### 4. Congelar el dataset tras validación
- Después de que ambos integrantes aprueben, ejecutar "Congelar dataset" en /validation
- Esto genera el hash SHA-256 que certifica la integridad del dataset
- Una vez congelado, NO modificar más etiquetas

---

## OPCIONAL — Mejora metodológica (si hay tiempo)

### 5. Medición comparativa manual vs asistido (A/B reducido)
**Protocolo propuesto (15-20 tickets):**
1. Seleccionar 15 tickets del conjunto de evaluación (mezcla de categorías)
2. **Escenario manual (sin IA):** Clasificar sin ver sugerencia de Gemini
   - Registrar: timestamp_inicio, timestamp_decision
   - Anotar: categoría elegida, prioridad asignada
3. **Escenario asistido (con IA):** Clasificar viendo la sugerencia de Gemini
   - Registrar: timestamp_inicio, timestamp_lectura_sugerencia, timestamp_decision
   - Anotar: ¿se aceptó la sugerencia? ¿se modificó? ¿cuánto?
   - Evaluar utilidad: 1-5
4. Cada integrante hace ambos escenarios (contrabalanceado)
5. Registrar en /evaluation (EvaluationManualPage y EvaluationAssistedPage)

**Métricas a obtener:**
- Tiempo promedio clasificación manual vs asistido
- % de acuerdo con sugerencia Gemini
- Número de correcciones realizadas

**Distinción importante:**
- Tiempo clasificación automática (Gemini): ~2.3 segundos (medido)
- Tiempo de decisión humana (revisión de sugerencia): PENDIENTE
- Tiempo total de resolución del ticket: PENDIENTE

---

## INFORMATIVO — No requiere acción inmediata

### 6. PO-10 y PO-14 (verificación con API real)
- PO-10: Consistencia entre pares equivalentes — verificar con resultados reales
- PO-14: Detección completa de información insuficiente — verificar con API real
- Estado: parcialmente verificado con la evaluación de 50 tickets (ver eval_039 como caso de PO-03)

### 7. Mejoras del prompt (conjunto de ajuste)
Si se quiere mejorar la accuracy de prioridad (meta no cumplida: 66.7% < 85%):
- Usar datasets/ajuste_10.json como conjunto de prueba
- NO usar los 50 tickets de evaluación definitivos para ajustar el prompt
- NO re-ejecutar la evaluación formal con el prompt modificado y presentarla como si fuera independiente
- Documentar mejoras en CAMBIOS_METODOLOGICOS_EVA3.md como "propuesta futura"
- Los resultados de cualquier nuevo experimento deben identificarse como "v2 prompt" separado

### 8. Validación de etiquetas (limitación metodológica — no requisito operativo)
La validación humana de las 50 etiquetas es una mejora metodológica, NO un requisito para
que la aplicación funcione. El sistema opera correctamente con las etiquetas actuales (IA-revisadas).
Si NO se realiza la validación humana, documentarlo como limitación en el informe final.

---

## Checklist de entrega

- [ ] Video demostración Cristopher (15 min)
- [ ] Video demostración Benjamin (15 min)
- [ ] Preparación defensa Cristopher (5 min)
- [ ] Preparación defensa Benjamin (5 min)
- [ ] Validación etiquetas /validation (Cristopher)
- [ ] Validación etiquetas /validation (Benjamin)
- [ ] Decisión eval_015 (impacto bajo o medio)
- [ ] Congelación del dataset
- [ ] (Opcional) Medición A/B 15-20 tickets
