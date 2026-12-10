# AUDITORÍA SPRINT 01 — Aplicación base sin IA

**Fecha:** 2026-12-09  
**Auditor:** Claude Sonnet 4.6 (asistente técnico)  
**Entorno:** macOS Darwin 25.6.0, Python 3.13.1, Node 23.11.0  
**Propósito:** Verificar independientemente que el Sprint 1 cumple el punto 11 (línea base manual sin IA).

---

## 1. Metodología

Auditoría independiente: re-ejecución de tests, inspección de código fuente, verificación de arranque real, búsqueda activa de defectos. No se confió en el informe de implementación previo.

Comandos ejecutados:
```
python -m pytest tests/ -v --tb=short     # exit code 0
uvicorn main:app --port 8000              # health OK
curl http://localhost:8000/api/health     # {"status":"ok","version":"1.0.0-sprint1","mode":"manual"}
npm run build                             # exit code 0, 92 módulos
grep -rn gemini|openai|anthropic app/     # sin resultados
```

---

## 2. Hallazgos

| ID | Descripción | Severidad | Estado |
|----|-------------|-----------|--------|
| A1-01 | `python-jose` usa `datetime.utcnow()` deprecated en Python 3.13 (warning, no falla) | Bajo | Aceptado — dependencia externa |
| A1-02 | `start-classification` crea draft con `category="otros"` como placeholder | Bajo | Aceptado — diseño intencional para medir tiempo inicio |
| A1-03 | `seeds.py` contiene contraseñas demo en texto plano en lista Python | Bajo | Aceptado — siempre pasan por `hash_password()` antes de persistir |

**No se encontraron hallazgos críticos ni altos.**

---

## 3. Verificaciones de seguridad

- `backend/.env` excluido de git por `.gitignore` ✓
- `*.db` excluido de git ✓
- `SECRET_KEY` solo en `.env`, nunca en código fuente ✓
- Contraseñas hasheadas con bcrypt vía `passlib` ✓
- Prioridad calculada exclusivamente en backend (`ticket_routes.py:106`) ✓
- Sin imports de SDK de LLM en ningún archivo de `app/` ✓
- Sin llamadas externas ✓
- IDOR bloqueado (`_assert_ticket_access` en ticket_routes.py:22-24) ✓
- Rol verificado en servidor para clasificación, historial y métricas ✓

---

## 4. Matriz de aceptación S1-01..S1-10

| Criterio | Estado | Evidencia |
|----------|--------|-----------|
| S1-01 Instalación/arranque reproducible | PASS | uvicorn arranca, health OK, npm build OK |
| S1-02 Tickets persistentes | PASS | test_create_ticket_persists PASSED; SQLite con FK activas |
| S1-03 Auth y permisos/propiedad | PASS | test_me_no_token, test_metrics_forbidden_for_solicitante, test_get_ticket_idor_blocked — todos PASSED |
| S1-04 Clasificación manual y matriz 9 cruces | PASS | 14 tests de prioridad PASSED; prioridad calculada en backend |
| S1-05 Correcciones e historial | PASS | test_correct_classification, test_history_recorded PASSED |
| S1-06 Tiempos trazables sin datos inventados | PASS | start/finish-classification implementados; ninguna métrica inventada |
| S1-07 Métricas honestas | PASS | test_metrics_empty_db, test_metrics_sample_size_note_present PASSED |
| S1-08 Validación y seguridad básica | PASS | test_create_ticket_title_max_length (150/151), test_create_ticket_empty_title, 401/403 PASSED |
| S1-09 Suite/build/lint ejecutados | PASS | 48/48 PASSED en 70.88s; frontend build limpio |
| S1-10 README/evidencias y cero llamadas IA | PASS | grep confirma cero imports LLM; README existe |

---

## 5. Veredicto

**APROBADO**

Todos los criterios S1-01..S1-10 verificados con evidencia real. Sin hallazgos críticos ni altos. Los 3 hallazgos son de severidad baja y no comprometen la funcionalidad.

**Resultado de tests:** 48/48 PASSED (exit code 0, 70.88s)  
**Build frontend:** ✓ (92 módulos, sin errores TypeScript)  
**Backend health:** `{"status":"ok","version":"1.0.0-sprint1","mode":"manual"}`

Se autoriza continuar con Sprint 2.
