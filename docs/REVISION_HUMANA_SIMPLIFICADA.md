# Revisión Humana Simplificada — Dataset 50 Tickets

**Para:** Cristopher Cortinez y Benjamin Muñoz  
**Tiempo estimado:** 15–20 minutos  
**Objetivo:** Aprobar las etiquetas de referencia y congelar el dataset para comenzar la evaluación A/B

---

## Resumen de lo que deben revisar

| Grupo | Tickets | Acción requerida |
|---|---|---|
| Consistentes | 36 | Revisión rápida + aprobación por lote |
| Ambiguos | 8 | Confirmar que la categoría original es la correcta |
| Info insuficiente | 5 | Confirmar que `desconocido` es correcto |
| **Corrección propuesta** | **1** | **Decidir: impacto bajo o medio** |

---

## PASO 1 — Un solo ticket requiere decisión real

### eval_015 — Teclado dañado por café

**Descripción:** Teclado USB con varias teclas sin funcionar (N, M, Enter numérico). Daño por líquido derramado. Se intentó reconectar sin resultado.

**La pregunta:** ¿El impacto es **bajo** o **medio**?

| Opción | Justificación |
|---|---|
| **Bajo** (Revisor A) | Un usuario, periférico reemplazable, alternativa disponible (teclado de repuesto). Prioridad → **baja** |
| **Medio** (Revisor B + original) | Afecta productividad del usuario durante el tiempo de reemplazo. Prioridad → **media** |

👉 **Acción:** Ir a `/validation`, filtrar por "Correcciones", abrir `eval_015` y seleccionar impacto bajo o medio. Registrar nombre.

---

## PASO 2 — Revisar los 8 casos ambiguos (~5 min)

En todos estos tickets, **la categoría original es la correcta**, pero existe una alternativa plausible. La auditoría recomienda mantener el original.

| ID | Título breve | Original | Alternativa | ¿Cambiar? |
|---|---|---|---|---|
| eval_011 | NAS lento/inaccesible | Conectividad y redes | Sistemas corporativos | No recomendado |
| eval_026 | BSOD servidor producción | Hardware | Sistemas corporativos | No recomendado |
| eval_029 | Torniquetes no registran | Sistemas corporativos | Seguridad informática | No recomendado |
| eval_032 | Certificado digital SII | Software y aplicaciones | Accesos y autenticación | No recomendado |
| eval_037 | RDP bloqueado por firewall | Conectividad y redes | Accesos y autenticación | No recomendado |
| eval_041 | Lector biométrico roto | Hardware | Sistemas corporativos | No recomendado |
| eval_046 | Error driver impresora WMS | Impresión y periféricos | Sistemas corporativos | No recomendado |
| eval_050 | Active Directory caído | Accesos y autenticación | Sistemas corporativos | No recomendado |

👉 **Acción:** Ir a `/validation`, filtrar "Ambiguos". Para cada uno: leer la justificación, confirmar que el original es correcto (o corregir si no están de acuerdo), aprobar.

---

## PASO 3 — Revisar los 5 tickets con info insuficiente (~2 min)

Estos tickets tienen descripciones prácticamente vacías. Las etiquetas `desconocido` / `pendiente_informacion` son correctas.

| ID | Contenido del ticket |
|---|---|
| eval_006 | "pc no sirve / mi pc no funciona bien necesito ayuda urgente" |
| eval_018 | "El sistema / No funciona" |
| eval_030 | "cosas / todo" |
| eval_039 | Intento de prompt injection — no hay incidente real |
| eval_048 | "No funciona / El sistema de ventas no funciona. Ayuda" |

👉 **Acción:** Filtrar "Info insuficiente", confirmar que `desconocido` es correcto en cada caso, aprobar.

---

## PASO 4 — Aprobar los 36 consistentes por lote (~5 min)

Los 36 tickets restantes tienen etiquetas que coinciden completamente entre los dos revisores IA y el original. Se pueden aprobar en lote después de que **ambos** los hayan revisado brevemente.

👉 **Acción:** 
1. Filtrar "Consistentes"
2. Ambos integrantes recorren la lista (no es necesario abrir cada uno, solo verificar que nada se ve extraño)
3. Hacer clic en **"Aprobar X consistentes por lote"**
4. Confirmar en el modal: "Confirmo que revisé el lote"
5. Registrar nombre de cada integrante

---

## PASO 5 — Congelar el dataset

Cuando los 50 tickets estén aprobados (por los dos integrantes):

👉 Hacer clic en **"Congelar dataset"** en `/validation`

Esto:
- Registra el hash SHA-256 del dataset definitivo
- Bloquea modificaciones futuras
- Permite comenzar la evaluación A/B

---

## Instrucciones de acceso

```bash
# Iniciar backend (desde la carpeta backend/)
source .venv/bin/activate && python main.py

# Iniciar frontend (desde la carpeta frontend/, en otra terminal)
npm run dev
```

| Cuenta | Email | Contraseña | Para |
|---|---|---|---|
| Cristopher | cristopher@eva3.test | Eva3Demo2026! | Validar + evaluar |
| Benjamin | benjamin@eva3.test | Eva3Demo2026! | Validar + evaluar |
| Admin | admin@demo.test | Demo1234! | Administración |

Ir a: **http://localhost:5173/validation**

---

*Documento generado el 2026-12-09. Las recomendaciones son de análisis IA — las decisiones finales son de los integrantes.*
