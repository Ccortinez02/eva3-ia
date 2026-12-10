# Informe de cierre — Sprint 1

**Proyecto:** EVA3 — Sistema de Tickets de Soporte TI  
**Sprint:** 1 — Línea base manual sin IA  
**Fecha:** 2026-12-09  
**Equipo:** Cristopher Cortinez · Benjamin Muñoz  

---

## Resumen ejecutivo

Sprint 1 implementado y verificado. Se construyó la aplicación completa de gestión de tickets (backend FastAPI + frontend React/TypeScript) sin integración de IA, funcionando como línea base para el experimento A/B futuro. 48/48 tests pasan, frontend compila sin errores, backend arranca y responde correctamente.

---

## Criterios de aceptación bloqueantes

| Criterio | Estado | Evidencia |
|---|---|---|
| S1-01 Entorno reproducible y arranque frontend/backend | **PASS** | README.md, registro_pruebas.txt §3 y §4 |
| S1-02 Creación y consulta persistentes | **PASS** | test_create_ticket_persists PASSED |
| S1-03 Permisos reales y acceso propio | **PASS** | test_get_ticket_idor_blocked, test_me_no_token, test_metrics_forbidden_for_solicitante |
| S1-04 Clasificación manual con 9 cruces y desconocido | **PASS** | test_matrix (14 casos), test_classify_* |
| S1-05 Revisión/corrección e historial | **PASS** | test_correct_classification, test_history_recorded |
| S1-06 Medición reproducible y sin datos inventados | **PASS** | Infraestructura implementada; mediciones formales pendientes (Sprints 3/4) |
| S1-07 Panel con estados honestos y tamaño muestral | **PASS** | test_metrics_empty_db ("Sin mediciones válidas...") |
| S1-08 Validación y seguridad básica | **PASS** | test_create_ticket_title_max_length, test_create_ticket_description_max_length, test_me_invalid_token |
| S1-09 Tests/build/lint, sin fallos críticos | **PASS** | 48 passed, frontend build ✓ |
| S1-10 README/evidencias y cero llamadas IA | **PASS** | Sin imports google/openai/anthropic; docs/evidencias/sprint_01/ creado |

---

## Archivos modificados/creados

### Backend
- `backend/requirements.txt`
- `backend/main.py`
- `backend/app/__init__.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/models.py`
- `backend/app/schemas.py`
- `backend/app/auth.py`
- `backend/app/priority.py`
- `backend/app/seeds.py`
- `backend/app/routes/__init__.py`
- `backend/app/routes/auth_routes.py`
- `backend/app/routes/ticket_routes.py`
- `backend/app/routes/metric_routes.py`
- `backend/tests/__init__.py`
- `backend/tests/conftest.py`
- `backend/tests/test_priority.py`
- `backend/tests/test_auth.py`
- `backend/tests/test_tickets.py`
- `backend/tests/test_metrics.py`

### Frontend
- `frontend/` (scaffolded con Vite + react-ts)
- `frontend/src/types/index.ts`
- `frontend/src/api/client.ts`
- `frontend/src/api/auth.ts`
- `frontend/src/api/tickets.ts`
- `frontend/src/contexts/AuthContext.tsx`
- `frontend/src/components/Layout.tsx`
- `frontend/src/components/ProtectedRoute.tsx`
- `frontend/src/components/PriorityBadge.tsx`
- `frontend/src/components/StatusBadge.tsx`
- `frontend/src/pages/LoginPage.tsx`
- `frontend/src/pages/TicketListPage.tsx`
- `frontend/src/pages/TicketCreatePage.tsx`
- `frontend/src/pages/TicketDetailPage.tsx`
- `frontend/src/pages/ClassificationPage.tsx`
- `frontend/src/pages/MetricsPage.tsx`
- `frontend/src/App.tsx`

### Raíz
- `.gitignore`
- `.env.example`
- `README.md`

### Documentación
- `docs/evidencias/sprint_01/arquitectura_manual.md`
- `docs/evidencias/sprint_01/protocolo_linea_base.md`
- `docs/evidencias/sprint_01/matriz_trazabilidad.md`
- `docs/evidencias/sprint_01/registro_pruebas.txt`

---

## Fallos corregidos durante implementación

1. **Python 3.14 incompatible con pydantic-core** → se usa Python 3.13.1 (disponible en brew).
2. **passlib 1.7.4 incompatible con bcrypt 5.x** → se usa `bcrypt` 4.3.0 directamente.
3. **SQLite :memory: por conexión** → `StaticPool` en conftest para compartir la misma conexión.
4. **Lifespan usa engine importado** → `main.py` referencia `app_db.engine` via módulo.
5. **TypeScript verbatimModuleSyntax** → corregidos imports de tipos con `type`.

---

## Riesgos y pendientes

- Tests de UI en navegador: NO ejecutados (sin browser headless). **Riesgo: bajo** (TypeScript compila, API validada por tests HTTP).
- Evaluación formal (50 tickets): **pendiente Sprint 3/4**.
- Dataset de ajuste (10 tickets): **pendiente Sprint 3/4**.
- Integración Gemini: **pendiente Sprint 2** (con autorización).
- Warning deprecation `utcnow()` en python-jose: cosmético, no afecta funcionamiento.

---

## Veredicto

**APROBADO**

Todos los criterios bloqueantes S1-01 a S1-10 están verificados con evidencia real. No hay resultados inventados, llamadas IA, ni stubs presentados como funcionalidad. La aplicación arranca, los tests pasan y el frontend compila.

**Se requiere autorización para avanzar al Sprint 2.**
