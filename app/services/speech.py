import io
import logging
import os
import wave
from typing import Optional, Set

import httpx
from mutagen import File as MutagenFile
from mutagen.wave import WAVE
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.errors import (
    BadRequestError,
    ForbiddenError,
    InternalServerError,
    UnauthorizedError,
)

from app.core.config import settings
from app.schemas import SpeechToTextResponse

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES: Set[str] = {"en-IN", "hi-IN"}
SUPPORTED_AUDIO_EXTENSIONS: Set[str] = {
    ".wav",
    ".mp3",
    ".m4a",
    ".ogg",
    ".opus",
    ".flac",
    ".aac",
    ".webm",
    ".amr",
    ".aiff",
}


class SpeechServiceException(Exception):
    """Base exception for speech service operations."""
    pass


class AudioValidationError(SpeechServiceException):
    """Raised when uploaded audio fails format, size, or duration validation."""
    pass


class SarvamAuthenticationError(SpeechServiceException):
    """Raised when Sarvam AI authentication fails or key is missing."""
    pass


class SarvamAPIError(SpeechServiceException):
    """Raised when external Sarvam AI communication fails."""
    pass


def get_audio_duration(file_bytes: bytes, filename: str = "") -> Optional[float]:
    """
    Attempts to calculate the duration of the audio in seconds.
    Tries standard library wave first, followed by mutagen parsers.
    """
    # 1. Standard wave parser for WAV audio
    try:
        with wave.open(io.BytesIO(file_bytes), "rb") as wf:
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            if framerate > 0:
                return nframes / float(framerate)
    except Exception:
        pass

    # 2. Mutagen WAVE parser
    try:
        w = WAVE(io.BytesIO(file_bytes))
        if w.info and getattr(w.info, "length", None) is not None:
            return float(w.info.length)
    except Exception:
        pass

    # 3. Generic mutagen File parser (MP3, OGG, FLAC, M4A, etc.)
    try:
        audio = MutagenFile(io.BytesIO(file_bytes))
        if audio and audio.info and getattr(audio.info, "length", None) is not None:
            return float(audio.info.length)
    except Exception:
        pass

    return None


def validate_audio_input(audio_bytes: bytes, filename: str, language_code: str) -> None:
    """
    Validates audio file and metadata before sending to Sarvam AI.
    """
    # 1. Validate language code
    if not language_code or language_code not in SUPPORTED_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_LANGUAGES))
        raise AudioValidationError(
            f"Unsupported language code '{language_code}'. Supported languages are: {allowed}."
        )

    # 2. Validate file existence and non-empty content
    if not audio_bytes or len(audio_bytes) == 0:
        raise AudioValidationError("The uploaded audio file is empty (0 bytes).")

    # 3. Validate file format extension
    ext = os.path.splitext(filename or "")[1].lower()
    if not ext or ext not in SUPPORTED_AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_AUDIO_EXTENSIONS))
        raise AudioValidationError(
            f"Unsupported audio format '{ext or 'unknown'}'. Supported formats: {allowed}."
        )

    # 4. Validate audio duration (<= 30.0s for synchronous REST API)
    duration = get_audio_duration(audio_bytes, filename)
    if duration is not None:
        max_limit = settings.MAX_AUDIO_DURATION_SECONDS
        if duration > max_limit:
            raise AudioValidationError(
                f"Audio duration ({duration:.2f}s) exceeds the maximum allowed limit of {max_limit:.0f} seconds for synchronous processing."
            )


def get_sarvam_client() -> AsyncSarvamAI:
    """
    Initializes and returns the AsyncSarvamAI client.
    Ensures API key is configured.
    """
    api_key = settings.SARVAM_API_KEY.strip() if settings.SARVAM_API_KEY else ""
    if not api_key or api_key == "your_sarvam_api_key_here":
        logger.error("SARVAM_API_KEY is not configured or contains placeholder.")
        raise SarvamAuthenticationError(
            "Sarvam AI API key is not configured in the backend environment."
        )
    return AsyncSarvamAI(api_subscription_key=api_key)


async def transcribe_audio(
    audio_bytes: bytes,
    filename: str,
    language_code: str,
    content_type: Optional[str] = None,
    client: Optional[AsyncSarvamAI] = None,
) -> SpeechToTextResponse:
    """
    Transcribes audio using Sarvam AI Saaras v4 model in 'transcribe' mode.
    Runs asynchronously without blocking FastAPI's event loop.
    """
    # Input validation
    validate_audio_input(audio_bytes, filename, language_code)

    # Initialize client if not provided
    sarvam_client = client or get_sarvam_client()

    # Determine fallback content type if not provided
    effective_content_type = content_type or "audio/wav"

    try:
        logger.info(
            "Sending transcription request to Sarvam AI (model=%s, lang=%s, file=%s, size=%d bytes)",
            settings.SARVAM_STT_MODEL,
            language_code,
            filename,
            len(audio_bytes),
        )

        response = await sarvam_client.speech_to_text.transcribe(
            file=(filename, audio_bytes, effective_content_type),
            model=settings.SARVAM_STT_MODEL,
            mode="transcribe",
            language_code=language_code,
        )

        logger.info(
            "Transcription completed successfully (request_id=%s)",
            response.request_id,
        )

        return SpeechToTextResponse(
            success=True,
            original_language=response.language_code or language_code,
            transcribed_text=(response.transcript or "").strip(),
            request_id=response.request_id,
        )

    except (UnauthorizedError, ForbiddenError) as exc:
        logger.error("Sarvam AI authentication error occurred.")
        raise SarvamAuthenticationError(
            "Authentication with Sarvam AI failed. Please verify API key configuration."
        ) from exc

    except BadRequestError as exc:
        # Extract clean error message without internal dumps
        error_msg = "Invalid audio or request payload rejected by Sarvam AI."
        if hasattr(exc, "body") and isinstance(exc.body, dict):
            inner_error = exc.body.get("error", {})
            if isinstance(inner_error, dict) and "message" in inner_error:
                error_msg = inner_error["message"]
        logger.warning("Sarvam AI rejected audio payload: %s", error_msg)
        raise AudioValidationError(error_msg) from exc

    except (InternalServerError, ApiError) as exc:
        logger.error("Sarvam AI service error: status=%s", getattr(exc, "status_code", "unknown"))
        raise SarvamAPIError(
            "Sarvam AI service encountered an error while processing the audio."
        ) from exc

    except httpx.HTTPError as exc:
        logger.error("Network error connecting to Sarvam AI: %s", str(exc))
        raise SarvamAPIError(
            "Failed to reach Sarvam AI service due to a network error or timeout."
        ) from exc

    except Exception as exc:
        logger.error("Unexpected error during speech-to-text processing: %s", type(exc).__name__)
        raise SarvamAPIError(
            "An unexpected error occurred while processing the audio transcription."
        ) from exc
