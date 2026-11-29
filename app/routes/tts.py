import logging
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db, save_record
from app.models import TextToSpeechRecord
from app.routes.history import validate_session_exists
from app.schemas import ErrorResponse, TextToSpeechRequest
from app.services.tts import (
    TTSAPIError,
    TTSAuthenticationError,
    TTSValidationError,
    get_speaker_for_language,
    synthesize_speech,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Text-to-Speech"])


@router.post(
    "/text-to-speech",
    response_class=Response,
    status_code=status.HTTP_200_OK,
    summary="Convert text to spoken audio",
    description=(
        "Converts text into spoken MP3 audio using Sarvam AI's Bulbul v4 Flash model. "
        "Supports Hindi ('hi-IN') with speaker 'kavya_hi_conversational' and "
        "English ('en-IN') with speaker 'simran_en_customer'. Maximum length is 2,500 characters."
    ),
    responses={
        200: {
            "content": {
                "audio/mpeg": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    }
                }
            },
            "description": "Binary MP3 audio stream of the synthesized speech.",
        },
        400: {"model": ErrorResponse, "description": "Validation error (empty text, >2,500 chars, unsupported language)"},
        500: {"model": ErrorResponse, "description": "Internal server or configuration error (missing/invalid API key)"},
        502: {"model": ErrorResponse, "description": "Sarvam AI external service or network error"},
    },
)
async def text_to_speech_endpoint(
    payload: TextToSpeechRequest,
    db: Session | None = Depends(get_db),
) -> Response:
    """
    Receives text and language code, validates inputs, and streams back binary MP3 audio.
    """
    validate_session_exists(db, payload.session_id)

    try:
        lang = payload.language_code.strip() if payload.language_code else ""
        audio_bytes, request_id = await synthesize_speech(
            text=payload.text,
            language_code=lang,
        )
        save_record(
            db,
            TextToSpeechRecord(
                session_id=payload.session_id,
                language_code=lang,
                speaker=get_speaker_for_language(lang),
                input_text=payload.text,
                audio_size_bytes=len(audio_bytes),
                request_id=request_id,
            ),
        )

        headers = {
            "Content-Disposition": "inline; filename=speech.mp3",
            "Content-Length": str(len(audio_bytes)),
        }
        if request_id:
            headers["X-Request-ID"] = request_id

        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers=headers,
        )

    except TTSValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except TTSAuthenticationError as exc:
        logger.error("Authentication error in TTS endpoint.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    except TTSAPIError as exc:
        logger.error("Sarvam AI TTS error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.error("Unexpected error in TTS endpoint: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during text-to-speech processing.",
        ) from exc
