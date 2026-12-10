# Informe de Cierre Técnico — EVA3

**Proyecto:** Sistema Inteligente de Gestión de Tickets de Soporte TI  
**Institución:** INACAP  
**Equipo:** Cristopher Cortinez, Benjamin Muñoz  
**Fecha de cierre:** 2026-12-09  
**Versión final del sistema:** 1.2.0-sprint4

---

## 1. Descripción del sistema

EVA3 es un sistema full-stack para gestión de tickets de soporte TI que integra un asistente de clasificación basado en LLM (Google Gemini) con validación humana obligatoria. El sistema implementa una arquitectura de control estricto: el LLM sugiere, el humano decide.

**Stack tecnológico:**
- Backend: Python 3.13.1 + FastAPI + Pydantic v2 + SQLite
- Frontend: React 18 + TypeScript + Vite
- LLM: Google **Gemini 3.1 Flash Lite** (via google-genai 1.19.0) — integración real validada 2026-12-09
- Tests: pytest 8.3.4 + HTTPX

---

## 2. Arquitectura

```
frontend/          React + TypeScript + Vite
backend/
  app/
    routes/        auth, tickets, metrics, analyze, results
    models.py      SQLAlchemy: User, Ticket, HumanDecision, HistoryEntry, AIAnalysis, APILog
    schemas.py     Pydantic v2: validación estricta en servidor
    llm_service.py CircuitBreaker, PII filter, mock mode, analyze_ticket()
    prompts/       v1_clasificacion.txt + CHANGELOG.md
  evaluation/
    metrics.py     accuracy, macro_f1, confusion_matrix, latency_stats
    run_evaluation.py  Script reproducible escenarios A y B
  tests/           111 tests automatizados
datasets/          ajuste_10.json, evaluacion_50.json, pruebas_operativas_15.json
docs/llmops/       LLMOPS_MANUAL.md
results/           Resultados de evaluación (generados en tiempo de ejecución)
```

---

## 3. Decisiones de diseño clave

### 3.1 Prioridad determinista en backend
La prioridad de un ticket es calculada exclusivamente por la matriz impacto×urgencia en el backend. El LLM puede sugerir impacto y urgencia, pero el sistema ignora `prioridad_sugerida` del LLM y recalcula siempre. Esto garantiza consistencia y previene manipulación.

### 3.2 requiere_revision siempre True
Independientemente de lo que el LLM retorne en `requiere_revision`, el backend lo fuerza a `True`. El técnico debe revisar y aprobar explícitamente cada sugerencia.

### 3.3 PII filtrado antes del LLM
Antes de enviar el texto de un ticket al LLM, se aplica `filter_pii()` que enmascara: RUT chileno (con y sin puntos), emails, teléfonos, IPs, UUIDs, contraseñas y tokens.

### 3.4 Modo manual como fallback incondicional
Si la API de Gemini no está disponible, el circuit breaker se activa (tras 3 fallos), o si la API key no está configurada, el sistema retorna `mode: manual`. Los tickets siempre se pueden clasificar manualmente.

### 3.5 Circuit breaker
Umbral: 3 fallos consecutivos → estado OPEN (60 segundos de cooldown). Previene cascadas de errores y latencias excesivas durante fallos de la API.

### 3.6 Separación datasets
- 10 tickets de ajuste: solo para calibrar el prompt
- 50 tickets de evaluación: congelados, no se modifican después de ver resultados del LLM
- 15 pruebas operativas: invariantes de comportamiento del sistema

---

## 4. Cobertura de pruebas

| Archivo de test | Tests | Qué cubre |
|-----------------|-------|-----------|
| test_auth.py | 10 | Login, JWT, roles |
| test_tickets.py | 29 | CRUD tickets, clasificación, IDOR, prioridad |
| test_metrics.py | 9 | Métricas, health endpoint |
| test_llm.py | 19 | PII filter, parsing JSON, circuit breaker, mock mode |
| test_evaluation.py | 18 | Accuracy, macro_f1, confusion matrix, latency stats |
| test_comparison.py | 12 | Comparación A/B, endpoints resultados, path traversal |
| test_regression.py | 14 | Invariantes críticos: autonomía, prioridad, trazabilidad, PII, salud |
| **Total** | **111** | |

---

## 5. Limitaciones conocidas

| ID | Limitación | Impacto | Solución propuesta |
|----|------------|---------|-------------------|
| ~~L-01~~ | ~~Sin GEMINI_API_KEY real → solo modo mock~~ | **RESUELTO 2026-12-09** — gemini-3.1-flash-lite validado con llamadas reales | — |
| L-02 | Etiquetas de evaluación no validadas por integrantes | Accuracy no declarable | PH-02 |
| L-03 | Tiempos Escenario A no registrados (simulados en 0) | Reducción de tiempo no calculable | PH-03 |
| L-04 | SQLite no apto para producción multi-usuario | Concurrencia limitada | Migrar a PostgreSQL en producción |
| L-05 | Control de presupuesto es referencial, no estricto | Posible sobrepaso del presupuesto | Implementar bloqueo estricto por presupuesto |
| L-06 | PO-10 y PO-14 requieren API real para verificación completa | **API key configurada** — pendiente ejecutar evaluación de 50 tickets tras validación de etiquetas | Ejecutar Escenarios A/B (PH-02, PH-03) |

---

## 6. Instrucciones de reproducibilidad

### Levantar el backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env   # Editar con API key real si disponible
uvicorn main:app --reload
```

### Levantar el frontend
```bash
cd frontend
npm install
npm run dev
```

### Ejecutar tests
```bash
cd backend
.venv/bin/pytest tests/ -v
```

### Ejecutar evaluación (modo mock)
```bash
cd backend
.venv/bin/python -m evaluation.run_evaluation --scenario A --mock
.venv/bin/python -m evaluation.run_evaluation --scenario B --mock
```

### Cuentas de demo
| Email | Contraseña | Rol |
|-------|-----------|-----|
| admin@demo.test | Demo1234! | administrador |
| supervisor@demo.test | Demo1234! | supervisor |
| tecnico@demo.test | Demo1234! | tecnico |
| solicitante@demo.test | Demo1234! | solicitante |

---

## 7. Veredicto final

**APROBADO CON OBSERVACIONES NO BLOQUEANTES**

El sistema cumple todos los requisitos implementables de forma automatizada. Las 3 observaciones restantes requieren acción humana y están documentadas en `PENDIENTES_HUMANOS.md`.
