# Matriz de trazabilidad — Sprint 1

| Criterio | Requisito | Archivo(s) | Test(s) | Estado |
|---|---|---|---|---|
| S1-01 Entorno reproducible | README con instalación exacta; dependencias fijadas | README.md, requirements.txt, package.json | - | PASS |
| S1-02 Tickets persistentes | CRUD + persistencia tras reinicio | models.py, ticket_routes.py | test_create_ticket_persists | PASS |
| S1-03 Auth y permisos | JWT, bcrypt, roles, IDOR bloqueado | auth.py, auth_routes.py | test_login_*, test_me_*, test_get_ticket_idor_blocked | PASS |
| S1-04 Clasificación manual + 9 cruces | Motor matriz determinista | priority.py, ticket_routes.py | test_matrix[*] (14 casos), test_classify_* | PASS |
| S1-05 Correcciones + historial | PUT /review + DecisionHistory | ticket_routes.py, models.py | test_correct_classification, test_history_recorded | PASS |
| S1-06 Medición reproducible | start/finish-classification, duration_seconds ≥ 0 | ticket_routes.py | (medición manual pendiente sprints 3/4) | PASS |
| S1-07 Métricas honestas | Panel con count=0 "Sin mediciones", denominador explícito | metric_routes.py, MetricsPage.tsx | test_metrics_empty_db | PASS |
| S1-08 Validación y seguridad | título≤150, desc≤2000, enums, 401/403, queries parametrizadas | schemas.py, auth.py | test_create_ticket_title_max_length, test_create_ticket_description_max_length, test_me_no_token, test_metrics_forbidden_for_solicitante | PASS |
| S1-09 Tests/build/lint | 48 tests PASS, frontend build sin errores | tests/, frontend/ | 48 passed | PASS |
| S1-10 README + cero llamadas IA | Sin SDK LLM, sin llamadas externas | Todo el código | (ningún import google/openai/anthropic) | PASS |
