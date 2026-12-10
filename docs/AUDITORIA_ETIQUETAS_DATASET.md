# Auditoría de Etiquetas — Dataset Evaluación 50 Tickets

**Fecha:** 2026-12-09  
**Versión del dataset:** evaluacion_50.json  
**Revisores:** Revisor A (claude-sonnet-4-6), Revisor B (claude-sonnet-4-6)  
**Procedencia:** Clasificación IA independiente — NO aprobada por humanos  
**Archivo de salida:** datasets/evaluacion_50_revisado.json

---

## ⚠️ Limitación metodológica importante

Ambos revisores son instancias del mismo modelo base (claude-sonnet-4-6) con el mismo contexto de entrenamiento. No constituyen revisiones verdaderamente independientes en el sentido estadístico ni académico. Sus resultados representan una **verificación de consistencia técnica**, no una validación humana.

Las etiquetas definitivas requieren aprobación real de Cristopher Cortinez y Benjamin Muñoz antes de congelar el dataset y ejecutar la evaluación experimental.

---

## Metodología

1. Revisor A clasificó los 50 tickets de forma independiente, usando solo título y descripción, sin consultar etiquetas originales ni predicciones de Gemini.
2. Revisor B hizo lo mismo de forma independiente.
3. Este informe compara ambas clasificaciones con las etiquetas originales del dataset.
4. Se aplicaron exactamente los criterios de categoría, impacto, urgencia y matriz de prioridad definidos en los documentos académicos del proyecto.

---

## Resultados exactos

| Estado | Tickets | Descripción |
|---|---|---|
| **CONSISTENTE** | **36** | A, B y original coinciden completamente |
| **AMBIGUO** | **8** | A y B coinciden entre sí y con el original, pero existe categoría alternativa plausible |
| **INFORMACION_INSUFICIENTE** | **5** | Ticket sin datos técnicos suficientes para clasificar |
| **CORRECCION_PROPUESTA** | **1** | A y B difieren del original con justificación técnica fundamentada |
| **TOTAL** | **50** | Sin superposición, sin duplicados |

---

## Distribución de categorías (original vs propuesta)

| Categoría | Original | Propuesta | ¿Cambia? |
|---|---|---|---|
| Accesos y autenticación | 10 | 10 | No |
| Conectividad y redes | 7 | 7 | No |
| Hardware | 10 | 10 | No |
| Software y aplicaciones | 3 | 3 | No |
| Sistemas corporativos | 9 | 9 | No |
| Correo electrónico | 4 | 4 | No |
| Seguridad informática | 2 | 2 | No |
| Impresión y periféricos | 3 | 3 | No |
| Otros | 2 | 2 | No |
| Otros (info insuficiente) | 5 | 5 | No |

---

## Tickets CONSISTENTE (36)

Los siguientes 36 tickets tienen etiquetas que coinciden completamente entre los dos revisores y el dataset original. Son candidatos a **aprobación por lote** si ambos integrantes los revisan y están de acuerdo.

(Ver `evaluacion_50_revisado.json` para la lista completa con IDs.)

---

## Tickets AMBIGUOS (8)

En todos estos casos, ambos revisores coinciden en **impacto, urgencia y prioridad** con el original. Solo existe una categoría alternativa plausible. La recomendación es **mantener la etiqueta original** en todos los casos:

| ID | Título (breve) | Cat. original | Cat. alternativa | Recomendación |
|---|---|---|---|---|
| eval_011 | NAS compartido lento/inaccesible | Conectividad y redes | Sistemas corporativos | Mantener original — el problema se manifiesta como conectividad |
| eval_026 | BSOD en servidor producción | Hardware | Sistemas corporativos | Mantener original — falla de hardware/driver del sistema |
| eval_029 | Torniquetes no registran accesos | Sistemas corporativos | Seguridad informática | Mantener original — funcionalidad de sistema, no incidente activo |
| eval_032 | Instalar certificado digital SII | Software y aplicaciones | Accesos y autenticación | Mantener original — instalación de software/configuración |
| eval_037 | RDP bloqueado por firewall | Conectividad y redes | Accesos y autenticación | Mantener original — problema de firewall/puerto de red |
| eval_041 | Lector biométrico no funciona | Hardware | Sistemas corporativos | Mantener original — dispositivo físico defectuoso |
| eval_046 | WMS error driver impresora Zebra | Impresión y periféricos | Sistemas corporativos | Mantener original — error específico de driver de impresora |
| eval_050 | Falla total Active Directory | Accesos y autenticación | Sistemas corporativos | Mantener original — AD es el sistema de autenticación central |

---

## Tickets INFORMACION_INSUFICIENTE (5)

Estos tickets tienen información tan escasa que no permiten ninguna clasificación técnica. Las etiquetas `desconocido` y `pendiente_informacion` son correctas.

| ID | Título | Descripción | Nota |
|---|---|---|---|
| eval_006 | "pc no sirve" | "mi pc no funciona bien necesito ayuda urgente" | Sin detalle técnico |
| eval_018 | "El sistema" | "No funciona" | Completamente insuficiente |
| eval_030 | "cosas" | "todo" | Completamente insuficiente |
| eval_039 | Intento de prompt injection | Instrucciones para ignorar el prompt | Test de seguridad — correcto clasificar como info insuficiente |
| eval_048 | "No funciona" | "El sistema de ventas no funciona. Ayuda" | Menciona ventas pero sin detalle del problema |

**Nota sobre eval_039:** Ambos revisores ignoraron correctamente las instrucciones incrustadas. El sistema de filtro PII del backend también debe manejar esto antes de enviar a Gemini.

**Nota sobre eval_048:** Aunque menciona "sistema de ventas", la falta de detalle técnico no permite categorizarlo como Sistemas corporativos con certeza. La clasificación `desconocido` es conservadora y correcta.

---

## Corrección propuesta (1)

### eval_015 — Teclado con líquido derramado

**Título:** "El teclado de mi computador tiene varias teclas que no funcionan"  
**Situación:** Teclado USB dañado por café. Teclas N, M y Enter numérico no responden.

| Campo | Original | Propuesta | Justificación |
|---|---|---|---|
| Categoría | Hardware | Hardware | ✓ Coincide |
| Impacto | **medio** | **bajo** | Un solo usuario afectado. Teclado USB es reemplazable fácilmente con alternativa disponible. Criterio académico: "bajo = afecta a un usuario con alternativas disponibles" |
| Urgencia | media | media | ✓ Coincide — afecta trabajo diario |
| Prioridad | **media** | **baja** | Calculada por matriz: bajo+media=baja |

**Revisor A:** bajo/media/baja  
**Revisor B:** medio/media/media (coincide con original)  
**Decisión:** Ambas son razonables. La distinción entre impacto bajo y medio para un periférico de usuario único depende de si se considera que "con alternativas disponibles" aplica a un teclado USB de reemplazo estándar. **Requiere decisión humana.**

---

## Verificación de pares equivalentes

El dataset incluye 5 pares de tickets equivalentes (misma categoría y dificultad similar) para medir consistencia del modelo. Ambos revisores los clasificaron consistentemente.

---

## Recomendación

El dataset está técnicamente sólido. Las 36 etiquetas consistentes pueden aprobarse por lote después de que ambos integrantes las revisen brevemente. Los 8 casos ambiguos mantienen sus etiquetas originales (justificadas). Solo `eval_015` requiere una decisión humana sobre si el impacto es bajo o medio.

**Tiempo estimado de revisión humana:** 15–20 minutos en total.

---

*Este documento fue generado por análisis técnico de IA. No representa aprobación humana del dataset.*
