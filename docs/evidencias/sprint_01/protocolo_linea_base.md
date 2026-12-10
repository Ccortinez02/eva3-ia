# Protocolo de medición de línea base — Sprint 1

## Objetivo

Medir el tiempo que un técnico tarda en clasificar manualmente un ticket (sin ayuda IA), para establecer la línea base del experimento A/B futuro.

## Definición de medición

- **Inicio**: el técnico abre voluntariamente la tarea de clasificación de un ticket disponible (clic en "Clasificar"). El sistema registra `measured_start` en UTC.
- **Fin**: el técnico confirma la clasificación y respuesta inicial (clic en "Confirmar clasificación"). El sistema registra `measured_end` en UTC.
- **Duración**: `duration_seconds = (measured_end - measured_start).total_seconds()`. Solo se guarda si ≥ 0.
- **Sesión**: cada intento lleva un `session_id` único (`manual-{timestamp}`).

## Estados de medición

| Estado | Descripción |
|---|---|
| `is_valid=True` | Clasificación completada y confirmada |
| `is_valid=False` | Medición iniciada pero no completada (abandono o recarga) |

## Reglas

1. Solo se incluyen duraciones con `is_valid=True` en las estadísticas del panel.
2. Las pausas no se excluyen (no hay mecanismo de pausa en este sprint).
3. El tiempo incluye lectura del ticket, decisión de categoría/impacto/urgencia y redacción de resumen/respuesta.
4. Esta misma política se aplicará al flujo asistido por IA en Sprint 2 (mismo inicio y fin lógico).
5. No derivar tiempo de clasificación a partir de `created_at` del ticket (incluye tiempo en cola).
6. Los tiempos de tests automatizados NO se guardan como rendimiento humano (fixtures separados).

## Protocolo para evaluación formal (Sprint 3/4)

1. Preparar 10 tickets de ajuste sintéticos (antes de la evaluación formal).
2. Preparar 50 tickets de evaluación con etiquetas de referencia ocultas al operador.
3. Preparar 15 pruebas operativas (PO-01..PO-15).
4. Alternar orden entre integrantes para mitigar efecto aprendizaje.
5. Registrar modo A (manual) y modo B (asistido) con los mismos casos.

## Datos almacenados por medición

- `ticket_id`, `reviewer_id`, `session_id`
- `measured_start` (UTC), `measured_end` (UTC), `duration_seconds`
- `is_valid`: si la medición es usable para comparación

## Estado actual

Las mediciones formales pertenecen a Sprints 3/4. El Sprint 1 solo prepara la infraestructura de medición.
