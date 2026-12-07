from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, init_db
from app.routers import auth, flights, vehicles


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Ucus Sonrasi Telemetri CSV Analiz ve Raporlama Portali",
    description="Aviyonik ucus sonrasi CSV verilerini bulut sanallastirma ortaminda isleyen API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Worker-Container"],
)


@app.middleware("http")
async def add_worker_container_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Worker-Container"] = settings.CONTAINER_ID
    return response


app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(flights.router)


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "container_id": settings.CONTAINER_ID,
        "db_dialect": engine.dialect.name,
    }
