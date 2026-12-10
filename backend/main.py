import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.models import Base
import app.database as app_db
from app.seeds import seed_demo_users
from app.routes.auth_routes import router as auth_router
from app.routes.ticket_routes import router as ticket_router
from app.routes.metric_routes import router as metric_router
from app.routes.analyze_routes import router as analyze_router
from app.routes.results_routes import router as results_router
from app.routes.validation_routes import router as validation_router
from app.routes.evaluation_routes import router as evaluation_router
from app.routes.experiment_routes import router as experiment_router


@asynccontextmanager
async def lifespan(application: FastAPI):
    # Uses module-level references so tests can redirect app_db.engine
    Base.metadata.create_all(bind=app_db.engine)
    db = app_db.SessionLocal()
    try:
        seed_demo_users(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="EVA3 — Sistema de Tickets TI",
    description="Sprint 5 — Preparación experimental, validación etiquetas, evaluación A/B",
    version="1.3.0-sprint5",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(ticket_router)
app.include_router(metric_router)
app.include_router(analyze_router)
app.include_router(results_router)
app.include_router(validation_router)
app.include_router(evaluation_router)
app.include_router(experiment_router)

app.version = "1.4.0-sprint5"


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version, "mode": "manual"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
