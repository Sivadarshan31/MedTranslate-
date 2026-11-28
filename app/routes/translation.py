import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db, save_record
from app.models import TranslationRecord
from app.routes.history import validate_session_exists
from app.schemas import (
    ErrorResponse,
    LanguageItem,
    LanguageListResponse,
    TextTranslationRequest,
    TextTranslationResponse,
)
from app.services.translation import (
    TranslationAPIError,
    TranslationAuthenticationError,
    TranslationValidationError,
    translate_text,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Translation"])


@router.get(
    "/languages",
    response_model=LanguageListResponse,
    summary="Get supported languages",
    description="Returns the list of languages currently supported by MediTranslate.",
)
async def get_supported_languages() -> LanguageListResponse:
    """
    Retrieve supported languages for medical translation.
    Currently supports English ('en') and Hindi ('hi').
    """
    return LanguageListResponse(
        supported_languages=[
            LanguageItem(code="en", name="English"),
            LanguageItem(code="hi", name="Hindi"),
        ]
    )


@router.post(
    "/translate/text",
    response_model=TextTranslationResponse,
    status_code=status.HTTP_200_OK,
    summary="Translate text",
    description=(
        "Translates text between English ('en-IN') and Hindi ('hi-IN') using "
        "Sarvam AI's sarvam-translate:v1 model. Maximum text length is 2,000 characters."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Validation error (empty text, >2,000 chars, unsupported language, identical source & target)"},
        500: {"model": ErrorResponse, "description": "Internal server or configuration error (missing/invalid API key)"},
        502: {"model": ErrorResponse, "description": "Sarvam AI external service or network error"},
    },
)
async def translate_text_endpoint(
    payload: TextTranslationRequest,
    db: Session | None = Depends(get_db),
) -> TextTranslationResponse:
    """
    Receives text with source and target language codes, validates the input,
    and returns translated text via Sarvam AI.
    """
    validate_session_exists(db, payload.session_id)

    try:
        result = await translate_text(
            text=payload.text,
            source_language=payload.source_language.strip() if payload.source_language else "",
            target_language=payload.target_language.strip() if payload.target_language else "",
        )
        save_record(
            db,
            TranslationRecord(
                session_id=payload.session_id,
                source_language=result.source_language,
                target_language=result.target_language,
                original_text=result.original_text,
                translated_text=result.translated_text,
                request_id=result.request_id,
            ),
        )
        return result

    except TranslationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except TranslationAuthenticationError as exc:
        logger.error("Authentication error in translation endpoint.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    except TranslationAPIError as exc:
        logger.error("Sarvam AI translation error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.error("Unexpected error in translation endpoint: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during text translation processing.",
        ) from exc
