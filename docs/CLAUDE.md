# EVA3 — instrucciones permanentes para Claude Code

## Contexto y fuentes
Proyecto INACAP: sistema inteligente de gestión de tickets de soporte TI. Equipo de dos estudiantes. Consultar `docs/` (pauta original, informe etapa 1 y TXT etapa 2 V2 corregida) antes de decisiones importantes. No editar fuentes académicas originales. Las metas son propuestas, no resultados. Si faltan documentos, informar cuáles y no inventar su contenido. Mantener trazabilidad entre requisitos, pruebas y evidencias.

## Alcance y arquitectura
- React + TypeScript + Vite, Python 3.11+ / FastAPI / Pydantic v2, SQLite; Git; pytest + HTTPX. Preferir monolito modular, sin infraestructura innecesaria. Fijar versiones realmente compatibles en lockfiles o requirements y registrar entorno.
- Sprint 1 exclusivamente manual; no SDK LLM, claves Gemini, llamadas externas, mocks presentados como IA ni integración anticipada. Sprint 2 recién con autorización: Gemini 3.1 Flash-Lite (gemini-3.1-flash-lite), Google GenAI SDK; Claude y GPT alternativas documentales.
- Mantener el sistema operativo sin IA. Claude Code es asistente de programación, no modelo integrado.
- Preservar trabajo existente, inspeccionar git status/diff antes de modificar. No borrar cambios ajenos, reset --hard, force-push, publicar repo, instalar globalmente o hacer commits/push sin permiso explícito. No activar servicios de pago ni gastar presupuesto sin aprobación.

## Negocio y datos
- Categorías: Accesos y autenticación; Conectividad y redes; Hardware; Software y aplicaciones; Sistemas corporativos; Correo electrónico; Seguridad informática; Impresión y periféricos; Otros.
- Impacto Alto/Medio/Bajo/Desconocido; urgencia Alta/Media/Baja/Desconocido. Matriz backend (urgencia Baja, Media, Alta): Alto = Media, Alta, Crítica; Medio = Baja, Media, Alta; Bajo = Baja, Baja, Media. Si falta información: Pendiente de información. No inventar causas, afectados ni urgencia. Validación humana obligatoria para decisiones; registrar quién, cuándo y motivo de correcciones. No aceptar prioridades arbitrarias del cliente.
- Título 150 caracteres, descripción 2000; validar cadenas vacías, límites, enums y permisos en servidor. Identificar propietario del ticket; solicitante accede solo a los suyos, técnico gestiona asignados/permitidos, supervisor supervisa y admin administra (propuesta de permisos, documentar). Proteger IDOR, SQLi y XSS; consultas parametrizadas, escape de salida, CORS restringido, contraseñas con hash seguro, autenticación y autorización reales. No guardar credenciales en texto plano.
- Solo datos sintéticos. No secretos en logs, screenshots, fixtures, commits ni frontend. .env ignorado, .env.example con placeholders. SQLite local fuera de Git; fixtures reproducibles separados. Registrar cambios y minimizar datos.
- En futuro: persistir antes de IA, filtrar información, validar JSON con Pydantic y reglas, separar sugerencia original, prioridad calculada y decisión final; no ejecutar herramientas/comandos ni enviar mensajes/cerrar incidentes automáticamente.

## Métricas y evaluación
- Conservar 10 casos de ajuste separados, 50 de evaluación congelados (etiquetas de referencia ocultas al operador y modelo), 15 pruebas operativas. No modificar el conjunto final para mejorar métricas. A/B con mismos casos y tareas, alternar orden. No confundir tiempo de API y tiempo total. Guardar tiempos observados, denominadores, fallos y abstenciones. Accuracy = aciertos/total; macro F1 por clases. Sin etiquetas no calcular exactitud.
- Metas: categoría >=90%, prioridad >=85%, reducción de tiempo >=60%, errores >=50% de reducción, utilidad >=85%, correcciones <=15%, JSON >=95%, latencia media <=10 s, disponibilidad >=95%, consistencia >=95%, revisión humana 100%, cero pérdida por fallas IA, cero acciones autónomas, costo <=3 CLP/ticket. Nunca declarar metas alcanzadas sin evidencia.
- Futuro: presupuesto 5000 CLP (2000 API + 3000 contingencia), estimación 1000 entrada/300 salida, máximo salida 500, margen 20%, 1000 CLP/USD supuesto, 5 solicitudes/min/usuario, 15 s/intento, 2 reintentos máximo y 35 s global, cuotas reales por cuenta. Reservar presupuesto antes de llamadas concurrentes. No invocar proveedores alternativos automáticamente. No usar datos reales.

## Flujo de trabajo obligatorio
1. Identificar sprint autorizado y criterios de aceptación, revisar estado Git y entorno.
2. Proponer plan corto, implementar cambios acotados, añadir pruebas. Preferir soluciones sencillas y tipadas. No dejar stubs como funcionalidad concluida.
3. Ejecutar pruebas, build, lint y verificaciones pertinentes; registrar comandos, salida, códigos de retorno, versiones y limitaciones. Diferenciar ejecución real, simulación, fixture y prueba no ejecutada. No alterar tests para ocultar fallos ni fabricar tiempos/resultados.
4. Mantener README con instalación reproducible, arquitectura, arranque, cuentas de demo sintéticas, permisos y pruebas. Evidencias en `docs/evidencias/sprint_XX/`, sin secretos ni datos reales.
5. Cerrar con informe: requisitos, archivos, pruebas pasadas/fallidas/no ejecutadas, fallos corregidos, riesgos pendientes, evidencia y veredicto APROBADO/CONDICIONAL/NO APROBADO. Solo APROBADO si criterios bloqueantes verificados. No avanzar al sprint siguiente automáticamente.

## Estructura orientativa
`frontend/`, `backend/`, `docs/`, `datasets/`, `tests/` o tests junto a backend/frontend, `results/`, `prompts/` (sprint 2), `.gitignore`, `.env.example`, `README.md`. Adaptar al repositorio existente, no duplicar estructuras sin necesidad. No almacenar mediciones falsas en results/. Etiquetar datos demo explícitamente.
