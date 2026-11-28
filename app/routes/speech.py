import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db, save_record
from app.models import SpeechTranscription
from app.routes.history import validate_session_exists
from app.schemas import ErrorResponse, SpeechToTextResponse
from app.services.speech import (
    AudioValidationError,
    SarvamAPIError,
    SarvamAuthenticationError,
    transcribe_audio,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Speech"])


@router.post(
    "/speech-to-text",
    response_model=SpeechToTextResponse,
    status_code=status.HTTP_200_OK,
    summary="Transcribe speech to text",
    description=(
        "Uploads an audio file and transcribes speech using Sarvam AI Saaras v4 model. "
        "Supports English ('en-IN') and Hindi ('hi-IN') audio recordings up to 30 seconds."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Validation error (invalid file, empty file, unsupported format or language, duration > 30s)"},
        500: {"model": ErrorResponse, "description": "Internal server or configuration error"},
        502: {"model": ErrorResponse, "description": "Sarvam AI external service or network error"},
    },
)
async def speech_to_text(
    file: UploadFile = File(..., description="Audio recording file (WAV, MP3, M4A, OGG, FLAC, WEBM, AAC)"),
    language_code: str = Form(..., description="Language code: 'en-IN' for English or 'hi-IN' for Hindi"),
    session_id: Optional[int] = Form(None, description="Optional consultation session ID"),
    db: Session | None = Depends(get_db),
) -> SpeechToTextResponse:
    """
    Receives an audio recording and converts it to text using Sarvam AI.
    """
    validate_session_exists(db, session_id)

    # 1. Validate file presence
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No audio file was uploaded.",
        )

    # 2. Read file content safely
    try:
        content = await file.read()
    except Exception as exc:
        logger.error("Failed to read uploaded file: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read the uploaded audio file.",
        ) from exc

    # 3. Call speech service
    try:
        result = await transcribe_audio(
            audio_bytes=content,
            filename=file.filename,
            language_code=language_code.strip() if language_code else "",
            content_type=file.content_type,
        )
        save_record(
            db,
            SpeechTranscription(
                session_id=session_id,
                filename=file.filename,
                content_type=file.content_type,
                audio_size_bytes=len(content),
                language_code=result.original_language,
                transcribed_text=result.transcribed_text,
                request_id=result.request_id,
            ),
        )
        return result

    except AudioValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except SarvamAuthenticationError as exc:
        logger.error("Authentication error in STT endpoint.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    except SarvamAPIError as exc:
        logger.error("Sarvam AI integration error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.error("Unexpected error in STT endpoint: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during speech-to-text processing.",
        ) from exc
