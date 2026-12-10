# Arquitectura — Sprint 1 (Línea base manual sin IA)

## Stack tecnológico

| Capa | Tecnología | Versión |
|---|---|---|
| Backend | Python | 3.13.1 |
| Backend | FastAPI | 0.115.5 |
| Backend | SQLAlchemy | 2.0.36 |
| Backend | Pydantic v2 | 2.10.3 |
| Backend | SQLite | (stdlib) |
| Backend | bcrypt | 4.3.0 |
| Backend | python-jose | 3.3.0 |
| Frontend | Node.js | 23.11.0 |
| Frontend | React | 18.x |
| Frontend | TypeScript | 5.x |
| Frontend | Vite | 8.x |
| Frontend | React Router | 6.x |

## Módulos backend

```
backend/
  main.py              Entrada FastAPI, lifespan (create_all + seeds)
  app/
    config.py          Settings (pydantic-settings, .env)
    database.py        Engine SQLite + FK PRAGMA + SessionLocal + Base
    models.py          ORM: User, Ticket, HumanDecision, DecisionHistory
    schemas.py         Pydantic v2: request/response shapes, enums, validators
    auth.py            bcrypt hash/verify, JWT create/decode, get_current_user, require_role
    priority.py        Matriz determinista 9 cruces + desconocido → pendiente_informacion
    seeds.py           4 cuentas demo sintéticas (idempotente)
    routes/
      auth_routes.py   POST /api/auth/login, GET /api/auth/me, POST /api/auth/logout
      ticket_routes.py CRUD tickets + review + correction + history + timing
      metric_routes.py GET /api/metrics, GET /api/health
  tests/
    conftest.py        SQLite :memory: + StaticPool, engine/session fixtures, auth_headers
    test_priority.py   14 casos de matriz
    test_auth.py       11 casos auth/permisos
    test_metrics.py    4 casos métricas
    test_tickets.py    19 casos CRUD/validaciones/IDOR/flujo
```

## Tablas activas (Sprint 1)

- **users**: id UUID, email, hashed_password (bcrypt), full_name, role, is_active, created_at
- **tickets**: id UUID, author_id FK, title (≤150), description (≤2000), status, mode="manual", timestamps
- **human_decisions**: id UUID, ticket_id FK, reviewer_id FK, category, impact, urgency, calculated_priority, summary, initial_response, note, medición start/end/duration, session_id, is_valid
- **decision_history**: id UUID, ticket_id FK, actor_id FK, action, field_changed, old_value, new_value, reason, timestamp

Tablas reservadas para Sprint 2 (no creadas): ai_analyses, prompt_versions, api_logs.

## Roles y permisos

| Acción | solicitante | tecnico | supervisor | administrador |
|---|---|---|---|---|
| Crear ticket | ✓ (propio) | ✓ | ✓ | ✓ |
| Ver tickets | Solo propios | Todos | Todos | Todos |
| Clasificar/corregir | ✗ | ✓ | ✓ | ✓ |
| Ver historial | ✗ | ✓ | ✓ | ✓ |
| Ver métricas | ✗ | ✓ | ✓ | ✓ |

## Decisiones de diseño

1. **bcrypt directo** (sin passlib): passlib 1.7.4 es incompatible con bcrypt 5.x; se usa `bcrypt` 4.3.0 directamente.
2. **StaticPool en tests**: SQLite `:memory:` crea bases separadas por conexión; `StaticPool` comparte una.
3. **Lifespan vía módulo**: `main.py` referencia `app_db.engine` (no importa directo) para que tests puedan redirigir el engine.
4. **Prioridad solo en backend**: el campo `calculated_priority` nunca se acepta del cliente; siempre se recalcula.
5. **Medición de tiempos**: `start-classification` crea un draft HumanDecision con `is_valid=False`; `review` crea la decisión final con `is_valid=True`; `finish-classification` cierra el intervalo en la decisión válida.
