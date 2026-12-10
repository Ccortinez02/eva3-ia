# EVA3 — Sistema de Tickets de Soporte TI (Sprint 1)

Proyecto INACAP · Aplicaciones de Inteligencia Artificial · Primavera 2026  
Equipo: Cristopher Cortinez · Benjamin Muñoz  
**Sprint 1 — Línea base manual sin IA**

---

## Requisitos

- Python 3.11+
- Node.js 18+
- npm 9+

---

## Instalación y arranque

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env          # ajustar SECRET_KEY si se desea
python main.py                   # arranca en http://localhost:8000
```

Primera ejecución crea la base de datos y las cuentas demo sintéticas automáticamente.

### Frontend

```bash
cd frontend
npm install
npm run dev                      # arranca en http://localhost:5173
```

---

## Cuentas demo sintéticas

| Email | Contraseña | Rol |
|---|---|---|
| admin@demo.test | Demo1234! | administrador |
| supervisor@demo.test | Demo1234! | supervisor |
| tecnico@demo.test | Demo1234! | tecnico |
| solicitante@demo.test | Demo1234! | solicitante |

> Datos completamente sintéticos. No usar en producción.

---

## Ejecutar tests

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -v
```

---

## API

- Documentación interactiva: http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

---

## Arquitectura

```
backend/   FastAPI + SQLAlchemy + SQLite
frontend/  React + TypeScript + Vite
docs/      Evidencias y documentación académica
```

Ver `docs/evidencias/sprint_01/arquitectura_manual.md` para detalle.

---

## Protocolo de medición

Ver `docs/evidencias/sprint_01/protocolo_linea_base.md`.

---

## Modo

**Modo manual — línea base sin IA.** No hay llamadas a LLM en este sprint.
