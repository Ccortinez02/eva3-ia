# PENDIENTE: Configurar GEMINI_API_KEY

## Estado
BLOQUEADO por credencial externa — integración real con LLM no ejecutada.

## Qué falta
Para activar la integración real con Gemini, se requiere una API key de Google AI Studio.

## Instrucciones paso a paso

1. Ir a https://aistudio.google.com/app/apikey
2. Crear o seleccionar un proyecto de Google Cloud
3. Generar una nueva API key
4. Verificar que el modelo `gemini-2.0-flash-lite` está disponible en la cuenta
5. Verificar cuota disponible (Free Tier o créditos)

## Configuración local

Editar el archivo `backend/.env` (nunca commitear):
```
GEMINI_API_KEY=AIza...tu_clave_aqui...
GEMINI_MODEL_ID=gemini-2.0-flash-lite
```

**NOTA:** El archivo `.env` está en `.gitignore`. Nunca compartir la API key en el repositorio, screenshots, logs o chat.

## Verificación

Una vez configurada:
```bash
cd backend
source .venv/bin/activate
uvicorn main:app --port 8000 &
sleep 3
curl -s http://localhost:8000/api/health | python3 -m json.tool
# Debe mostrar: "llm_configured": true
```

## Presupuesto
- Límite total académico: 5.000 CLP (≈ USD 5)
- API budget: 2.000 CLP (≈ USD 2)
- Contingencia: 3.000 CLP
- Tarifa referencial Gemini 2.0 Flash-Lite: verificar en https://ai.google.dev/pricing
- NO activar facturación sin autorización del equipo

## Estado actual de las pruebas
- Tests con mock: 19/19 PASSED ✓
- Prueba real con API: NO EJECUTADA (falta API key)
- Criterio S2-02 (integración SDK real verificada): CONDICIONAL

## Nota académica
Las pruebas simuladas no sustituyen la evidencia de llamada real exigida por la EVA3.
Al configurar la API key, ejecutar al menos 1-3 llamadas smoke con tickets sintéticos y documentar en `docs/evidencias/sprint_02/smoke_real.md`.
