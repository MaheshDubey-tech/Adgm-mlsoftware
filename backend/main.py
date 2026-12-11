import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, SessionLocal, engine
from .ml.model_registry import seed_initial_data_and_models
from .routers import analytics, aero, ml, overview, reports, sensors, studio


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data_and_models(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ADGM INTELLIGENCE API",
    description="Machine Learning, Sensor Intelligence & Non-Weaponized Aerodynamic Research Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(overview.router)
app.include_router(sensors.router)
app.include_router(aero.router)
app.include_router(ml.router)
app.include_router(analytics.router)
app.include_router(reports.router)
app.include_router(studio.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "platform": "ADGM INTELLIGENCE",
        "mode": "offline-ready",
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and not os.environ.get("VERCEL"):
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
