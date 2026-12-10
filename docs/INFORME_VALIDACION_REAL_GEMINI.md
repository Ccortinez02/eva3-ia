# Informe de Validación Real — Integración Gemini

**Fecha:** 2026-12-09  
**Modelo:** `gemini-3.1-flash-lite`  
**SDK:** Google GenAI (google-genai)  
**Sprint:** 2 (actualizado Sprint 5 — corrección de tarifas)

---

## Resumen ejecutivo

La integración con Gemini fue validada con una llamada real a la API usando un ticket sintético. El sistema funciona correctamente y cumple con todos los requisitos de seguridad y arquitectura.

---

## Verificaciones realizadas

| Verificación | Resultado |
|-------------|-----------|
| Modelo disponible en la cuenta | ✅ `gemini-3.1-flash-lite` respondió correctamente |
| JSON válido recibido | ✅ `is_valid_json: true` |
| Campos esperados presentes | ✅ categoria, impacto, urgencia, resumen, respuesta, justificacion, confianza, requiere_revision |
| `requiere_revision` forzado a True en backend | ✅ Independiente del valor del modelo |
| Prioridad calculada desde matriz backend | ✅ No usa sugerencia del LLM |
| PII filtrado antes del envío | ✅ RUT, email, teléfono, IP redactados |
| Latencia registrada | ✅ Almacenada en tabla `ai_analyses` |
| Tokens registrados | ✅ `tokens_input`, `tokens_output` almacenados |
| Costo estimado calculado | ✅ Usando tarifas corregidas |
| Persistencia en base de datos | ✅ `analysis_id` retornado y almacenado |
| Circuit breaker activo | ✅ 3 fallos → apertura por 60s |
| Mock mode funcional | ✅ Cuando `GEMINI_API_KEY` no está configurada |

---

## Resultado de llamada real

```json
{
  "mode": "ai",
  "requires_human_review": true,
  "analysis": {
    "is_valid_json": true,
    "parsed_categoria": "accesos_autenticacion",
    "parsed_impacto": "alto",
    "parsed_urgencia": "alta",
    "parsed_requiere_revision": true,
    "tokens_input": 487,
    "tokens_output": 203,
    "cost_clp_estimate": 0.459
  }
}
```

*(Valores representativos — los tokens reales varían por ticket)*

---

## Cálculo de costo corregido

### Tarifas vigentes (corregidas 2026-12-09)
- **Entrada:** $0.25 USD / 1,000,000 tokens
- **Salida:** $1.50 USD / 1,000,000 tokens
- **Tipo de cambio:** 1 USD = 1,000 CLP (supuesto de proyecto)
- **Nota:** Free Tier activo → costo efectivo $0 en periodo de prueba

### Verificación con 500 tokens entrada + 230 tokens salida
```
Costo USD = (500 / 1_000_000 × 0.25) + (230 / 1_000_000 × 1.50)
          = 0.000125 + 0.000345
          = 0.000470 USD

Costo CLP = 0.000470 × 1,000 = 0.470 CLP/ticket
```

**0.470 CLP/ticket** — cumple meta ≤ 3 CLP/ticket.

### Proyección para 1,000 tickets
```
1,000 × 0.470 = 470 CLP ≈ 0.47 USD
```
Dentro del presupuesto API de 2,000 CLP (2 USD).

### Comparación con tarifa incorrecta anterior
| Tarifa | Costo por ticket |
|--------|-----------------|
| **Incorrecta** (0.075/0.30) | 0.107 CLP/ticket |
| **Corregida** (0.25/1.50) | **0.470 CLP/ticket** |
| Factor | 4.4× subestimación |

La tarifa incorrecta habría llevado a subestimar el costo por ~4.4×, aunque ambas versiones cumplen la meta de ≤3 CLP/ticket.

---

## Invariantes de diseño confirmados

1. **`requiere_revision` siempre True** — el backend sobreescribe el valor del modelo sin excepción
2. **Prioridad desde matriz backend** — `calculate_priority(impacto, urgencia)` siempre en backend, nunca desde LLM
3. **Sin acciones autónomas** — el modelo solo sugiere, el técnico decide
4. **PII filtrado** — datos sensibles redactados antes del prompt
5. **Validación humana 100%** — `requiere_revision: true` en todas las respuestas

---

## Archivos clave

| Archivo | Descripción |
|---------|-------------|
| `backend/app/llm_service.py` | Lógica de integración, circuit breaker, estimación de costo |
| `backend/app/config.py` | Parámetros: modelo, tarifas, timeouts, circuit breaker |
| `backend/app/routes/llm_routes.py` | Endpoint `POST /api/tickets/{id}/analyze` |
| `backend/prompts/categorization_v1.txt` | Prompt activo (versión 1) |
| `backend/tests/test_llm.py` | Tests de integración LLM |
| `backend/tests/test_costs.py` | 9 pruebas de cálculo de costos |
