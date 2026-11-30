from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.database import check_db_connection, init_db
from app.routes.history import router as history_router
from app.routes.prescription import router as prescription_router
from app.routes.speech import router as speech_router
from app.routes.translation import router as translation_router
from app.routes.tts import router as tts_router
from app.schemas import DatabaseHealthResponse, HealthResponse, RootResponse


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize PostgreSQL tables on application startup."""
    init_db()
    yield


# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "MediTranslate is an AI-powered medical communication assistant enabling "
        "multilingual conversations between doctors and patients."
    ),
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# Configure CORS Middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "Content-Disposition", "Content-Length"],
)

# Include Routers
app.include_router(translation_router)
app.include_router(speech_router)
app.include_router(tts_router)
app.include_router(prescription_router)
app.include_router(history_router)

# Serve React Frontend UI at /ui
FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST_DIR.is_dir():
    app.mount("/ui", StaticFiles(directory=str(FRONTEND_DIST_DIR), html=True), name="frontend")


@app.get(
    "/",
    response_model=RootResponse,
    tags=["General"],
    summary="Root endpoint",
    description="Returns a welcome message and the running status of the API.",
)
async def read_root() -> RootResponse:
    return RootResponse(
        message="Welcome to MediTranslate API",
        status="running",
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["General"],
    summary="Health check endpoint",
    description="Returns the operational health status of the API service.",
)
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="healthy",
    )


@app.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    tags=["General"],
    summary="Database health check endpoint",
    description="Verifies live connectivity to the hosted PostgreSQL database.",
)
async def database_health_check() -> DatabaseHealthResponse:
    connected = check_db_connection()
    return DatabaseHealthResponse(
        status="connected" if connected else "disconnected",
        database="postgresql",
    )
