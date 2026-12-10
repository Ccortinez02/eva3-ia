# Guía de Evaluación Humana — EVA3

**Versión:** 1.4.0 · **Fecha:** 2026-12-09  
**Proyecto:** Sistema inteligente de gestión de tickets TI — INACAP Maipú  
**Asignatura:** Aplicaciones de Inteligencia Artificial · Docente: Jorge Saavedra

---

## Distribución de tickets (protocolo contrabalanceado)

| Integrante | Sesión 1 | Sesión 2 |
|---|---|---|
| Cristopher Cortinez | Grupo A (25 tickets) — **Manual** (sin IA) | Grupo B (25 tickets) — **Asistido** (con Gemini) |
| Benjamin Muñoz | Grupo A (25 tickets) — **Asistido** (con Gemini) | Grupo B (25 tickets) — **Manual** (sin IA) |

**Resultado esperado:**
- 50 evaluaciones manuales (25 por integrante)
- 50 evaluaciones asistidas (25 por integrante)
- Cada ticket evaluado 2 veces: 1 manual + 1 asistido, por integrantes diferentes
- **100 mediciones humanas totales**

**Por qué este orden:** El contrabalanceo mitiga el efecto de aprendizaje. Cristopher ve el Grupo A sin IA primero; Benjamin lo ve con IA. Para el Grupo B se invierten los roles. Así cada ticket tiene una medición manual y una asistida por distintas personas.

---

## Cuentas de evaluación

```
Cristopher Cortinez: cristopher@eva3.test / Eva3Demo2026!
Benjamin Muñoz:      benjamin@eva3.test  / Eva3Demo2026!
```

> **Importante:** Cambiar la contraseña al primer uso. Ir a ajustes de cuenta o pedirle al admin.

Ambas cuentas tienen rol **supervisor** — pueden validar etiquetas y ejecutar evaluaciones.

---

## Inicio de la aplicación

```bash
# Terminal 1 — Backend
cd backend && source .venv/bin/activate && python main.py
# → http://localhost:8000

# Terminal 2 — Frontend  
cd frontend && npm run dev
# → http://localhost:5173
```

---

## Fase 1 — Validación de etiquetas (hacer PRIMERO, ambos integrantes)

> ⚠️ No ejecutar ninguna evaluación hasta que el dataset esté congelado.

1. Iniciar sesión con la cuenta correspondiente (cristopher@eva3.test o benjamin@eva3.test)
2. Ir al menú → **Validación**
3. Para cada uno de los 50 tickets:
   - Leer el título y descripción
   - Revisar la categoría, impacto y urgencia propuestos
   - Si estás de acuerdo: hacer clic en **Aprobar**
   - Si necesitas corregir: cambiar los valores y hacer clic en **Corregir**
   - Escribir observaciones si hay algo ambiguo
4. Cuando los dos hayan revisado el mismo ticket:
   - Si coinciden → el sistema marca como **Consensuado**
   - Si difieren → el sistema marca como **Desacuerdo** — deben resolverlo juntos y actualizar
5. Con los 50 tickets consensuados: hacer clic en **Congelar dataset**
   - Esto genera un hash SHA-256 del dataset + etiquetas aprobadas
   - Después de congelar no se pueden modificar etiquetas

**Ver progreso:** Menú → **Progreso Exp.** (muestra X/50 por integrante en tiempo real)

---

## Fase 2 — Evaluaciones A/B

### Sesión 1 de Cristopher — Grupo A, Manual

1. Iniciar sesión como `cristopher@eva3.test`
2. Ir al menú → **Eval. Manual**
3. Seleccionar "Cristopher Cortinez" como evaluador
4. El sistema muestra los 25 tickets del Grupo A, uno a la vez
5. Para cada ticket:
   - Leer título y descripción completos
   - Hacer clic en **Comenzar** (inicia el cronómetro)
   - Seleccionar categoría, impacto y urgencia
   - La prioridad se calcula automáticamente (no se puede modificar)
   - Escribir un resumen breve y una respuesta inicial
   - Hacer clic en **Confirmar** (detiene el cronómetro)
6. Si necesitas interrumpir: usar **Abandonar** (se puede retomar)
7. No consultar recursos externos durante la clasificación
8. No mirar las evaluaciones del otro integrante

### Sesión 1 de Benjamin — Grupo A, Asistido

1. Iniciar sesión como `benjamin@eva3.test`
2. Ir al menú → **Eval. Asistida**
3. Seleccionar "Benjamin Muñoz" como evaluador
4. Para cada ticket del Grupo A:
   - Leer título y descripción
   - Hacer clic en **Comenzar** (inicia el cronómetro total)
   - Hacer clic en **Analizar con Gemini** (inicia temporizador LLM)
   - Revisar la sugerencia de Gemini: categoría, impacto, urgencia, resumen, justificación
   - La prioridad siempre la calcula el backend (no Gemini)
   - Aprobar, corregir o ignorar la sugerencia
   - Registrar la utilidad de la respuesta (1-5 estrellas)
   - Hacer clic en **Confirmar revisión** (detiene cronómetro total)
5. Se registra automáticamente: tiempo total, latencia Gemini, correcciones realizadas

### Sesión 2 de Cristopher — Grupo B, Asistido

(mismo procedimiento que Benjamin Sesión 1, pero con los tickets del Grupo B)

### Sesión 2 de Benjamin — Grupo B, Manual

(mismo procedimiento que Cristopher Sesión 1, pero con los tickets del Grupo B)

---

## Fase 3 — Verificar resultados

1. Ir a **Progreso Exp.** y verificar que el contador muestre 100/100 mediciones
2. Ir a **Métricas** para ver los resultados calculados automáticamente
3. Cuando 100/100: aparece el botón **Exportar resultados (JSON)**
4. Exportar y guardar como evidencia académica

---

## Limitaciones metodológicas

- **Muestra pequeña:** 25 tickets por evaluador por escenario. Los resultados tienen alta varianza.
- **Un solo evaluador por escenario por ticket:** No hay réplicas independientes.
- **Efecto aprendizaje:** Mitigado por el contrabalanceo, pero no eliminado. La persona que ve el ticket segundo ya tiene cierta familiaridad con él aunque sea diferente el contexto.
- **No cegamiento completo:** Los evaluadores saben en qué escenario están.
- **Datos sintéticos:** Los resultados no son generalizables a tickets reales sin validación externa.
- Estos resultados son un indicador académico, no un estudio científico controlado.

---

## Qué hacer si hay un error

- **"Ya evaluaste este ticket":** El sistema muestra el ticket siguiente automáticamente. No es un error.
- **Gemini no responde:** El sistema muestra el modo manual como respaldo. Registrar en observaciones.
- **Se cortó la sesión:** Volver a Eval. Manual/Asistida — el sistema detecta la sesión en progreso y permite retomar.
- **Dataset descongelado inesperadamente:** No puede pasar — una vez congelado no se puede descongelar sin acceso directo a la DB.

---

## Verificar el progreso

URL directa: `http://localhost:5173/experiment/progress`

Muestra:
- Validación: Cristopher X/50, Benjamin X/50, Consensuadas X/50
- Evaluaciones: tabla 2×2 (Cristopher/Benjamin × Manual/Asistido)
- Total: X/100 mediciones
