from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.speech import router as speech_router
from app.routes.translation import router as translation_router
from app.routes.tts import router as tts_router
from app.schemas import HealthResponse, RootResponse

# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "MediTranslate is an AI-powered medical communication assistant enabling "
        "multilingual conversations between doctors and patients."
    ),
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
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
