import base64
import binascii
import logging
import re
from typing import Optional, Set, Tuple

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.errors import (
    BadRequestError,
    ForbiddenError,
    InternalServerError,
    TooManyRequestsError,
    UnauthorizedError,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_TTS_LANGUAGES: Set[str] = {"en-IN", "hi-IN"}

# Regex patterns for language script validation:
# Hindi requires at least one Devanagari character (U+0900 to U+097F or Devanagari Extended U+A8E0 to U+A8FF).
# English requires at least one Latin alphabetic character (a-z, A-Z).
DEVANAGARI_PATTERN = re.compile(r"[\u0900-\u097F\uA8E0-\uA8FF]")
ENGLISH_PATTERN = re.compile(r"[a-zA-Z]")


class TTSServiceException(Exception):
    """Base exception for Text-to-Speech operations."""
    pass


class TTSValidationError(TTSServiceException):
    """Raised when text or language code fails validation."""
    pass


class TTSAuthenticationError(TTSServiceException):
    """Raised when Sarvam AI authentication fails or API key is missing."""
    pass


class TTSAPIError(TTSServiceException):
    """Raised when external Sarvam AI communication or audio synthesis fails."""
    pass


def get_speaker_for_language(language_code: str) -> str:
    """
    Selects the fixed, configured speaker for the specified language.
    Does not allow arbitrary client speaker selection.
    """
    if language_code == "hi-IN":
        return settings.SARVAM_TTS_SPEAKER_HI
    elif language_code == "en-IN":
        return settings.SARVAM_TTS_SPEAKER_EN
    else:
        allowed = ", ".join(sorted(SUPPORTED_TTS_LANGUAGES))
        raise TTSValidationError(
            f"Unsupported language code '{language_code}'. Supported languages are: {allowed}."
        )


def validate_tts_input(text: str, language_code: str) -> None:
    """
    Validates input text and language code before sending to Sarvam AI.
    """
    # 1. Reject empty or whitespace-only text
    if not text or not text.strip():
        raise TTSValidationError("Text cannot be empty or contain only whitespace.")

    # 2. Reject text exceeding maximum length (2,500 characters)
    max_len = settings.MAX_TTS_TEXT_LENGTH
    if len(text) > max_len:
        raise TTSValidationError(
            f"Text length ({len(text)} characters) exceeds maximum allowed limit of {max_len} characters."
        )

    # 3. Reject unsupported language codes
    if not language_code or language_code not in SUPPORTED_TTS_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_TTS_LANGUAGES))
        raise TTSValidationError(
            f"Unsupported language code '{language_code}'. Supported languages are: {allowed}."
        )

    # 4. Reject text that does not contain characters from the allowed language
    if language_code == "hi-IN":
        if not DEVANAGARI_PATTERN.search(text):
            raise TTSValidationError(
                "Text must contain at least one character from the allowed languages."
            )
    elif language_code == "en-IN":
        if not ENGLISH_PATTERN.search(text):
            raise TTSValidationError(
                "Text must contain at least one character from the allowed languages."
            )


def get_sarvam_client() -> AsyncSarvamAI:
    """
    Initializes and returns the AsyncSarvamAI client.
    Ensures API key is configured.
    """
    api_key = settings.SARVAM_API_KEY.strip() if settings.SARVAM_API_KEY else ""
    if not api_key or api_key == "your_sarvam_api_key_here":
        logger.error("SARVAM_API_KEY is not configured or contains placeholder.")
        raise TTSAuthenticationError(
            "Sarvam AI API key is not configured in the backend environment."
        )
    return AsyncSarvamAI(api_subscription_key=api_key)


async def synthesize_speech(
    text: str,
    language_code: str,
    client: Optional[AsyncSarvamAI] = None,
) -> Tuple[bytes, Optional[str]]:
    """
    Converts text to speech using Sarvam AI 'bulbul:v4-flash' model.
    Returns a tuple of (audio_bytes, request_id).
    Runs asynchronously without blocking FastAPI's event loop.
    """
    # Validate inputs
    validate_tts_input(text, language_code)

    # Determine speaker
    speaker = get_speaker_for_language(language_code)

    # Initialize client if not injected
    sarvam_client = client or get_sarvam_client()

    clean_text = text.strip()

    try:
        logger.info(
            "Sending TTS request to Sarvam AI (model=%s, lang=%s, speaker=%s, length=%d chars)",
            settings.SARVAM_TTS_MODEL,
            language_code,
            speaker,
            len(clean_text),
        )

        response = await sarvam_client.text_to_speech.convert(
            text=clean_text,
            language_code=language_code,
            speaker=speaker,
            model=settings.SARVAM_TTS_MODEL,
            output_audio_codec="mp3",
        )

        if not response.audios or len(response.audios) == 0:
            logger.error("Sarvam AI returned an empty audio list.")
            raise TTSAPIError("Sarvam AI returned an empty audio response.")

        raw_b64 = response.audios[0]
        if not raw_b64 or not raw_b64.strip():
            logger.error("Sarvam AI returned an empty audio string.")
            raise TTSAPIError("Sarvam AI returned an empty audio response.")

        try:
            audio_bytes = base64.b64decode(raw_b64)
        except binascii.Error as exc:
            logger.error("Failed to decode base64 audio response: %s", exc)
            raise TTSAPIError("Failed to decode base64 audio response from Sarvam AI.") from exc

        if len(audio_bytes) == 0:
            logger.error("Decoded audio payload is 0 bytes.")
            raise TTSAPIError("Sarvam AI returned an empty audio payload.")

        logger.info(
            "TTS synthesis successful (bytes=%d, request_id=%s)",
            len(audio_bytes),
            response.request_id,
        )

        return audio_bytes, response.request_id

    except (UnauthorizedError, ForbiddenError) as exc:
        logger.error("Sarvam AI authentication error occurred during TTS.")
        raise TTSAuthenticationError(
            "Authentication with Sarvam AI failed. Please verify API key configuration."
        ) from exc

    except BadRequestError as exc:
        error_msg = "Invalid TTS request rejected by Sarvam AI."
        if hasattr(exc, "body") and isinstance(exc.body, dict):
            inner_error = exc.body.get("error", {})
            if isinstance(inner_error, dict) and "message" in inner_error:
                error_msg = inner_error["message"]
        logger.warning("Sarvam AI rejected TTS request: %s", error_msg)
        raise TTSValidationError(error_msg) from exc

    except TooManyRequestsError as exc:
        logger.warning("Sarvam AI rate limit exceeded during TTS.")
        raise TTSAPIError(
            "Sarvam AI rate limit exceeded. Please try again shortly."
        ) from exc

    except (InternalServerError, ApiError) as exc:
        logger.error("Sarvam AI TTS service error: status=%s", getattr(exc, "status_code", "unknown"))
        raise TTSAPIError(
            "Sarvam AI service encountered an error while synthesizing speech."
        ) from exc

    except httpx.HTTPError as exc:
        logger.error("Network error connecting to Sarvam AI TTS: %s", str(exc))
        raise TTSAPIError(
            "Failed to reach Sarvam AI service due to a network error or timeout."
        ) from exc

    except TTSServiceException:
        raise

    except Exception as exc:
        logger.error("Unexpected error during TTS processing: %s", type(exc).__name__)
        raise TTSAPIError(
            "An unexpected error occurred during text-to-speech processing."
        ) from exc
