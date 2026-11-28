from app.routes.speech import router as speech_router
from app.routes.translation import router as translation_router
from app.routes.tts import router as tts_router

__all__ = ["translation_router", "speech_router", "tts_router"]
