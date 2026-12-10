# Manual LLMOps — EVA3

Guía operativa para gestionar el ciclo de vida del LLM integrado en el sistema.

---

## 1. Versionado de prompts

Los prompts de clasificación se almacenan en `backend/app/prompts/`.  
Cada versión es un archivo de texto: `v{N}_clasificacion.txt`.  
El changelog se mantiene en `backend/app/prompts/CHANGELOG.md`.

**Para crear una nueva versión:**
1. Copiar `vN_clasificacion.txt` → `v(N+1)_clasificacion.txt`
2. Registrar los cambios en `CHANGELOG.md` con fecha, autor y motivo
3. Actualizar `PROMPT_VERSION=v(N+1)` en `.env`
4. Re-ejecutar evaluación (run_evaluation.py --scenario B) para medir impacto
5. Comparar con resultados anteriores en `/api/results/compare`
6. Solo adoptar la nueva versión si los resultados mejoran o no empeoran

**Nunca modificar una versión ya evaluada.**

---

## 2. Rollback de prompt

Si una nueva versión empeora las métricas:
1. Restaurar `ACTIVE_PROMPT_FILE=v{N-1}_clasificacion.txt` en `.env`
2. Reiniciar el backend
3. Registrar el rollback en `CHANGELOG.md` con fecha y motivo
4. Los resultados de la versión problemática se conservan en `results/` con su timestamp

---

## 3. Circuit breaker

El servicio LLM tiene un circuit breaker configurable:

| Parámetro | Default | Variable de entorno |
|-----------|---------|---------------------|
| Umbral de fallos | 3 | `LLM_CIRCUIT_BREAKER_THRESHOLD` |
| Tiempo de reset | 60 s | `LLM_CIRCUIT_BREAKER_RESET_SECONDS` |

**Estados:**
- **Closed** (normal): llamadas al LLM habilitadas
- **Open** (abierto): 3+ fallos consecutivos → retorna modo manual automáticamente
- **Half-open** (semi-abierto): después del tiempo de reset, intenta una llamada

**Indicadores de apertura en logs:**
```
[circuit_breaker] OPEN — {n} fallos consecutivos
[circuit_breaker] RESET — intentando nueva llamada
```

---

## 4. Monitoreo de costos

Tabla `api_logs` registra: tokens de entrada/salida, latencia, costo CLP estimado, éxito/fallo.

**Consultar consumo acumulado (SQLite):**
```sql
SELECT 
  COUNT(*) as llamadas,
  SUM(tokens_input) as tokens_in,
  SUM(tokens_output) as tokens_out,
  SUM(cost_clp_estimate) as costo_clp,
  AVG(latency_ms) as latencia_media_ms
FROM api_logs
WHERE success = 1;
```

**Presupuesto:** 2000 CLP API (5000 CLP total con contingencia)  
**Alerta:** Revisar manualmente cuando `SUM(cost_clp_estimate) > 1600` (80% del límite API)

---

## 5. Gestión de incidentes

### Fallo total del LLM (API caída)
- El sistema activa modo manual automáticamente vía circuit breaker
- Los tickets se pueden clasificar manualmente sin interrupción
- **Ningún ticket se pierde**: el status queda como `en_revision` hasta revisión

### Respuesta JSON inválida del LLM
- `is_valid_json = false` en la tabla `ai_analyses`
- El endpoint retorna `mode: manual`
- El técnico clasifica manualmente
- **No se acepta clasificación automática si el JSON es inválido**

### API key inválida o expirada
- El sistema carga sin clave → modo manual completo
- Ver `PENDIENTE_API_KEY.md` para instrucciones de configuración

### Respuesta anómala (p. ej. categoría desconocida)
- `LLMSuggestionParsed` rechaza la respuesta (extra=forbid, enum estricto)
- El técnico recibe `mode: manual`

---

## 6. Perfiles de uso

| Perfil | Descripción | Acción sobre la sugerencia |
|--------|-------------|---------------------------|
| **Tecnico** | Clasifica tickets asignados, puede solicitar análisis LLM | Puede aplicar sugerencia (botón explícito) |
| **Supervisor** | Supervisa clasificaciones, valida calidad | Puede corregir clasificaciones |
| **Administrador** | Administra sistema, configura permisos | Acceso completo |
| **Solicitante** | Solo ve sus propios tickets | Sin acceso al análisis LLM |

**El LLM nunca cierra tickets, envía respuestas ni cambia estados de forma autónoma.**

---

## 7. Métricas de calidad LLM

Revisar periódicamente:
- **Tasa de abstención** (`abstenciones / total`): si > 15%, revisar prompt
- **Tasa de JSON inválido** (`is_valid_json=false / total`): si > 5%, revisar prompt
- **Latencia p95**: si > 15s, revisar timeouts y reintentos
- **Tasa de correcciones humanas**: si > 15%, revisar calidad del LLM

---

## 8. Checklist de despliegue

Antes de habilitar el LLM en producción:

- [ ] `GEMINI_API_KEY` configurada y verificada con una llamada de prueba
- [ ] Presupuesto reservado (no iniciar sin saldo suficiente)
- [ ] Datasets de evaluación validados por ambos integrantes
- [ ] Escenario A ejecutado y resultados guardados
- [ ] Escenario B ejecutado con API real (no mock)
- [ ] Comparación A/B revisada y aceptada por supervisor
- [ ] Rollback documentado y probado
- [ ] `.env` NO incluido en git (verificar `.gitignore`)
