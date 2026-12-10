# Auditoría Preexperimental — EVA3

**Fecha:** 2026-12-09  
**Estado:** LISTO PARA VALIDACIÓN HUMANA  
**Sprint:** 3-5 (preexperimental)

---

## 1. Corrección de tarifas de costo

### Problema detectado
El código original usaba tarifas incorrectas hardcodeadas en `llm_service.py`:
- Entrada: $0.075/M tokens (incorrecto)
- Salida: $0.30/M tokens (incorrecto)

### Corrección aplicada
Tarifas actualizadas según documentación del proveedor:
- Entrada: **$0.25/M tokens**
- Salida: **$1.50/M tokens**

### Verificación (500 tokens entrada + 230 tokens salida)
```
Costo USD = (500/1_000_000 × 0.25) + (230/1_000_000 × 1.50)
          = 0.000125 + 0.000345
          = 0.000470 USD
Costo CLP = 0.000470 × 1000 = 0.470 CLP/ticket
```
**Resultado: 0.470 CLP/ticket** (cumple meta ≤3 CLP/ticket).

Tarifa antigua habría dado 0.107 CLP/ticket (subestimación ~4.4×).

### Archivos modificados
- `backend/app/config.py` — `llm_cost_per_m_input_usd=0.25`, `llm_cost_per_m_output_usd=1.50`
- `backend/app/llm_service.py` — `estimate_cost_clp()` usa parámetros de config
- `backend/tests/test_costs.py` — 9 pruebas de costos (todas pasan)

---

## 2. Auditoría del dataset de evaluación (50 tickets)

### Resultado
**0 inconsistencias en la matriz de prioridad.**

Todos los 50 tickets tienen `prioridad` coherente con `impacto` × `urgencia` según la matriz determinista.

### Hallazgo: soporte@empres4.com en eval_014
El ticket `eval_014` contiene el texto `soporte@empres4.com`. Esta es una dirección **sintética e intencional** — el ticket describe un caso de phishing con dominio typosquatting (`empres4.com` en lugar de `empresa.com`). No es información real ni PII. Categoría correcta: `seguridad_informatica`.

### Distribución de categorías (50 tickets)
| Categoría | Conteo |
|-----------|--------|
| accesos_autenticacion | 7 |
| conectividad_redes | 6 |
| hardware | 5 |
| software_aplicaciones | 7 |
| sistemas_corporativos | 6 |
| correo_electronico | 5 |
| seguridad_informatica | 6 |
| impresion_perifericos | 4 |
| otros | 4 |

### Distribución de prioridades
| Prioridad | Conteo |
|-----------|--------|
| critica | 6 |
| alta | 14 |
| media | 18 |
| baja | 12 |

---

## 3. Nuevas tablas de base de datos

| Tabla | Propósito |
|-------|-----------|
| `dataset_validations` | Validación humana de etiquetas de referencia |
| `dataset_freezes` | Registro de congelamiento del dataset |
| `evaluation_sessions` | Sesiones de evaluación A/B con cronometría |

---

## 4. Nuevos endpoints backend

### Validación (`/api/validation/`)
| Método | Endpoint | Rol mínimo |
|--------|----------|------------|
| GET | `/tickets` | supervisor |
| GET | `/tickets/{id}` | supervisor |
| POST | `/tickets/{id}` | supervisor |
| GET | `/progress` | supervisor |
| POST | `/freeze` | supervisor |
| GET | `/dataset-frozen` | supervisor |

### Evaluación (`/api/evaluation/`)
| Método | Endpoint | Rol mínimo |
|--------|----------|------------|
| POST | `/start/{ticket_ref_id}` | tecnico |
| POST | `/finish/{ticket_ref_id}` | tecnico |
| POST | `/abort/{ticket_ref_id}` | tecnico |
| GET | `/sessions` | supervisor |
| GET | `/summary` | supervisor |

**Invariante**: Las etiquetas de referencia nunca se devuelven en endpoints de evaluación.

---

## 5. Nuevas páginas frontend

| Ruta | Página | Rol |
|------|--------|-----|
| `/validation` | ValidationPage | supervisor/admin |
| `/evaluation/manual` | EvaluationManualPage | tecnico+ |
| `/evaluation/assisted` | EvaluationAssistedPage | tecnico+ |

---

## 6. Resultado de pruebas

```
142 passed, 106 warnings in 110.46s
```

Distribución:
- `test_costs.py`: 9 pruebas (tarifas corregidas)
- `test_validation.py`: 8 pruebas
- `test_evaluation_sessions.py`: 10 pruebas
- `test_metrics_summary.py`: 5 pruebas
- `test_regression.py`: 15 pruebas (aislamiento corregido)
- Resto: 95 pruebas anteriores

---

## 7. Build frontend

```
✓ 95 modules transformed.
dist/assets/index-ANq6gCxC.js  371.63 kB │ gzip: 110.54 kB
✓ built in 90ms
```
Sin errores TypeScript.

---

## 8. Veredicto

**CONDICIONAL** — Sistema listo para fase de validación humana.

**Bloqueante pendiente**: Los 50 tickets de evaluación deben ser validados manualmente por ambos integrantes usando la interfaz `/validation` antes de ejecutar la evaluación definitiva A/B.

**No ejecutar evaluación definitiva hasta que**:
1. Ambos integrantes hayan revisado los 50 tickets
2. Todos los tickets estén en estado `aprobado` o `corregido` (no `desacuerdo`)
3. Se haya ejecutado el congelamiento del dataset desde `/validation`
