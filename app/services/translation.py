import logging
from typing import Optional, Set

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
from app.schemas import TextTranslationResponse

logger = logging.getLogger(__name__)

SUPPORTED_TRANSLATION_LANGUAGES: Set[str] = {"en-IN", "hi-IN"}


class TranslationServiceException(Exception):
    """Base exception for translation service operations."""
    pass


class TranslationValidationError(TranslationServiceException):
    """Raised when translation input parameters fail validation."""
    pass


class TranslationAuthenticationError(TranslationServiceException):
    """Raised when Sarvam AI authentication fails or API key is missing."""
    pass


class TranslationAPIError(TranslationServiceException):
    """Raised when external Sarvam AI communication or processing fails."""
    pass


def validate_translation_input(text: str, source_language: str, target_language: str) -> None:
    """
    Validates text, source language, and target language.
    """
    # 1. Reject empty or whitespace-only text
    if not text or not text.strip():
        raise TranslationValidationError("Translation text cannot be empty or contain only whitespace.")

    # 2. Reject text longer than maximum limit (2,000 characters)
    max_len = settings.MAX_TRANSLATION_TEXT_LENGTH
    if len(text) > max_len:
        raise TranslationValidationError(
            f"Text length ({len(text)} characters) exceeds the maximum allowed limit of {max_len} characters."
        )

    # 3. Validate source language
    if not source_language or source_language not in SUPPORTED_TRANSLATION_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_TRANSLATION_LANGUAGES))
        raise TranslationValidationError(
            f"Unsupported source language '{source_language}'. Supported languages are: {allowed}."
        )

    # 4. Validate target language
    if not target_language or target_language not in SUPPORTED_TRANSLATION_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_TRANSLATION_LANGUAGES))
        raise TranslationValidationError(
            f"Unsupported target language '{target_language}'. Supported languages are: {allowed}."
        )

    # 5. Reject identical source and target languages
    if source_language == target_language:
        raise TranslationValidationError(
            f"Source and target languages cannot be identical ('{source_language}')."
        )


def get_sarvam_client() -> AsyncSarvamAI:
    """
    Initializes and returns the AsyncSarvamAI client.
    Ensures API key is configured.
    """
    api_key = settings.SARVAM_API_KEY.strip() if settings.SARVAM_API_KEY else ""
    if not api_key or api_key == "your_sarvam_api_key_here":
        logger.error("SARVAM_API_KEY is not configured or contains placeholder.")
        raise TranslationAuthenticationError(
            "Sarvam AI API key is not configured in the backend environment."
        )
    return AsyncSarvamAI(api_subscription_key=api_key)


async def translate_text(
    text: str,
    source_language: str,
    target_language: str,
    client: Optional[AsyncSarvamAI] = None,
) -> TextTranslationResponse:
    """
    Translates text using Sarvam AI 'sarvam-translate:v1' model.
    Runs asynchronously without blocking FastAPI's event loop.
    """
    # Validate input fields
    validate_translation_input(text, source_language, target_language)

    # Initialize client if not injected
    sarvam_client = client or get_sarvam_client()

    clean_text = text.strip()

    try:
        logger.info(
            "Sending translation request to Sarvam AI (model=%s, %s -> %s, length=%d chars)",
            settings.SARVAM_TRANSLATION_MODEL,
            source_language,
            target_language,
            len(clean_text),
        )

        response = await sarvam_client.text.translate(
            input=clean_text,
            source_language_code=source_language,
            target_language_code=target_language,
            model=settings.SARVAM_TRANSLATION_MODEL,
        )

        logger.info(
            "Translation completed successfully (request_id=%s)",
            response.request_id,
        )

        return TextTranslationResponse(
            success=True,
            original_text=clean_text,
            translated_text=(response.translated_text or "").strip(),
            source_language=source_language,
            target_language=target_language,
            request_id=response.request_id,
        )

    except (UnauthorizedError, ForbiddenError) as exc:
        logger.error("Sarvam AI authentication error occurred.")
        raise TranslationAuthenticationError(
            "Authentication with Sarvam AI failed. Please verify API key configuration."
        ) from exc

    except BadRequestError as exc:
        error_msg = "Invalid translation request rejected by Sarvam AI."
        if hasattr(exc, "body") and isinstance(exc.body, dict):
            inner_error = exc.body.get("error", {})
            if isinstance(inner_error, dict) and "message" in inner_error:
                error_msg = inner_error["message"]
        logger.warning("Sarvam AI rejected translation payload: %s", error_msg)
        raise TranslationValidationError(error_msg) from exc

    except TooManyRequestsError as exc:
        logger.warning("Sarvam AI rate limit exceeded.")
        raise TranslationAPIError(
            "Sarvam AI rate limit exceeded. Please try again shortly."
        ) from exc

    except (InternalServerError, ApiError) as exc:
        logger.error("Sarvam AI service error: status=%s", getattr(exc, "status_code", "unknown"))
        raise TranslationAPIError(
            "Sarvam AI service encountered an error while processing the translation."
        ) from exc

    except httpx.HTTPError as exc:
        logger.error("Network error connecting to Sarvam AI: %s", str(exc))
        raise TranslationAPIError(
            "Failed to reach Sarvam AI service due to a network error or timeout."
        ) from exc

    except Exception as exc:
        logger.error("Unexpected error during translation processing: %s", type(exc).__name__)
        raise TranslationAPIError(
            "An unexpected error occurred while processing the text translation."
        ) from exc
