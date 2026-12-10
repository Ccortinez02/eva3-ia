# Guía de Demostración — EVA3

**Para:** Presentación académica (video + defensa oral)  
**Duración estimada del flujo completo:** 10-12 minutos

---

## Preparación previa (5 minutos)

1. Iniciar backend:
   ```bash
   cd backend && source .venv/bin/activate && uvicorn main:app --reload
   ```
2. Iniciar frontend:
   ```bash
   cd frontend && npm run dev
   ```
3. Abrir navegador en `http://localhost:5173`

---

## Flujo de demostración

### Paso 1 — Crear un ticket como solicitante (2 min)

1. Iniciar sesión: `solicitante@demo.test` / `Demo1234!`
2. Crear ticket:
   - Título: "No puedo imprimir en color desde esta mañana"
   - Descripción: "La impresora HP del área de ventas solo imprime en blanco y negro. Necesito imprimir los informes para la reunión del lunes. El problema empezó hoy a las 9 AM."
3. Mostrar: el ticket queda en estado "Recibido"

---

### Paso 2 — Clasificar como técnico (manual) (2 min)

1. Cerrar sesión e iniciar como: `tecnico@demo.test` / `Demo1234!`
2. Ir a la lista de tickets → abrir el ticket creado
3. Clasificar manualmente:
   - Categoría: Impresión y periféricos
   - Impacto: Medio
   - Urgencia: Media
   - Resumen: "Problema de impresión en color en HP área ventas"
   - Respuesta inicial: "Revisaremos la impresora y los cartuchos de toner de color."
4. Enviar → mostrar prioridad calculada automáticamente: **Media**

---

### Paso 3 — Usar el asistente IA (si GEMINI_API_KEY está configurada) (2 min)

1. En el mismo ticket, hacer clic en "Analizar con IA"
2. Mostrar el panel de sugerencia del LLM:
   - Resaltar el badge rojo "REVISIÓN HUMANA OBLIGATORIA"
   - Leer la sugerencia de categoría e impacto
   - Señalar que la prioridad final es calculada por el sistema, no por la IA
3. Hacer clic en "Aplicar sugerencia" (o rechazarla)
4. Destacar: **el técnico siempre decide**

> Si no hay API key: mostrar el mensaje de modo mock y explicar que es una sugerencia simulada.

---

### Paso 4 — Corregir una clasificación (1 min)

1. Como supervisor (`supervisor@demo.test` / `Demo1234!`), abrir el ticket clasificado
2. Corregir la categoría con un motivo: "Según revisión presencial, es un problema de hardware"
3. Mostrar el historial de cambios con actor, campo, valores y motivo

---

### Paso 5 — Panel de métricas (1 min)

1. Ir a Métricas
2. Mostrar estadísticas operativas
3. Si hay resultados A/B: hacer clic en "Ver comparación A/B"

---

## Puntos clave para mencionar en la defensa

1. **Control de autonomía**: el LLM nunca clasifica ni cierra tickets automáticamente
2. **Prioridad determinista**: la matriz impacto×urgencia en el backend no puede ser manipulada por el LLM
3. **Privacidad**: datos como RUT, emails y contraseñas son filtrados antes de llegar al LLM
4. **Resiliencia**: si el LLM falla, el modo manual siempre funciona
5. **Trazabilidad**: cada corrección queda registrada con actor, campo, valor anterior/nuevo y motivo
6. **111 tests automatizados**: verifican todos los invariantes críticos

---

## Preguntas frecuentes en defensa

**¿Por qué el LLM no puede clasificar solo?**  
Porque la clasificación afecta la prioridad y la asignación de recursos. Una clasificación incorrecta podría causar que un problema crítico no sea atendido a tiempo. La revisión humana es un control de calidad obligatorio.

**¿Qué pasa si el LLM da una prioridad errónea?**  
El sistema ignora `prioridad_sugerida` del LLM. La prioridad se calcula siempre con la matriz impacto×urgencia en el backend. Hay un test específico (`test_priority_not_from_llm`) que verifica esto.

**¿Qué pasa si la API de Gemini cae?**  
El circuit breaker detecta 3 fallos consecutivos y activa el modo manual. Los tickets se pueden clasificar normalmente. Ningún ticket se pierde.

**¿Cómo se mide si el LLM es mejor que el operador manual?**  
Con los escenarios A (manual) y B (IA), comparando accuracy de categoría y prioridad sobre los 50 tickets del conjunto de evaluación. La comparación se muestra en MetricsPage → "Ver comparación A/B".
