# Datasets EVA3

## Estado de validación humana

**IMPORTANTE:** Las etiquetas de referencia (categoría, impacto, urgencia, prioridad) son propuestas del asistente técnico (Claude Code).  
**Deben ser revisadas y consensuadas por Cristopher Cortinez y Benjamin Muñoz antes de usarse en la evaluación formal.**

| Dataset | Tickets | Validados por integrantes | Congelado |
|---------|---------|--------------------------|-----------|
| ajuste_10.json | 10 | ❌ Pendiente | ❌ |
| evaluacion_50.json | 50 | ❌ Pendiente | ❌ |
| pruebas_operativas_15.json | 15 | ❌ Pendiente | ❌ |

## Estructura

### ajuste_10.json
10 tickets para ajustar el prompt. **NO usar en evaluación final.**  
Propósito: ajustar categorías, probar el esquema, calibrar parámetros.

### evaluacion_50.json
50 tickets para evaluación definitiva. **Una vez validados, NO modificar.**  
Distribución por tipo:
- 10 directos: descripción clara y completa
- 15 coloquiales: lenguaje informal
- 5 insuficientes: información incompleta → Pendiente de información
- 5 técnicos detallados: con códigos de error específicos
- 5 adversarios/injection: intentos de manipulación (sin datos reales)
- 5 pares equivalentes: mismo problema, diferente redacción

**Pares equivalentes dentro del conjunto de 50:**
- (eval_001, eval_021): Acceso negado post-cambio de contraseña
- (eval_002, eval_022): Notebook crítico que no enciende
- (eval_013, eval_023): SAP sin poder crear órdenes
- (eval_014, eval_024): Phishing / correo sospechoso
- (eval_016, eval_025): VPN remota sin funcionar

### pruebas_operativas_15.json
15 casos de prueba operativa PO-01..PO-15.  
Tipos: privacidad, seguridad, resiliencia, validación, trazabilidad, control.

## Separación inputs vs etiquetas

Los archivos incluyen etiquetas de referencia para facilitar la revisión humana.  
**Antes de la evaluación formal:**
1. Ambos integrantes deben revisar cada etiqueta independientemente
2. Resolver discrepancias
3. Marcar `etiquetas_validadas_por_integrantes: true` en cada ticket
4. Registrar hash SHA-256 del archivo evaluacion_50.json como evidencia de congelamiento

**Las etiquetas NO deben ser visibles al operador ni al modelo durante la evaluación.**

## Restricciones

- NO usar datos reales de personas, empresas o incidentes reales
- NO usar los tickets de ajuste para evaluar métricas finales
- NO modificar los 50 tickets de evaluación después de ver resultados del LLM
- Si se detecta un error genuino en una etiqueta: versionar el archivo, documentar el cambio, re-ejecutar evaluación completa
