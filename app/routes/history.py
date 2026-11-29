from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import (
    ConsultationSession,
    SpeechTranscription,
    TextToSpeechRecord,
    TranslationRecord,
)
from app.schemas import (
    ConsultationSessionCreate,
    ConsultationSessionDetailResponse,
    ConsultationSessionResponse,
    ErrorResponse,
    SpeechTranscriptionItem,
    TTSHistoryItem,
    TranslationHistoryItem,
)

router = APIRouter(prefix="/api", tags=["History & Sessions"])


def require_db(db: Session | None = Depends(get_db)) -> Session:
    """Ensure an active database session is available."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured.",
        )
    return db


def validate_session_exists(db: Session | None, session_id: Optional[int]) -> None:
    """Validate that an optional consultation session exists before running an activity."""
    if session_id is None or db is None:
        return
    if db.get(ConsultationSession, session_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consultation session {session_id} not found.",
        )


def _list_records(
    db: Session,
    model,
    session_id: Optional[int],
    limit: int,
    offset: int,
):
    stmt = select(model).order_by(model.created_at.desc(), model.id.desc())
    if session_id is not None and hasattr(model, "session_id"):
        stmt = stmt.where(model.session_id == session_id)
    return db.scalars(stmt.offset(offset).limit(limit)).all()


@router.post(
    "/sessions",
    response_model=ConsultationSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a consultation session",
    responses={503: {"model": ErrorResponse}},
)
def create_session(
    payload: ConsultationSessionCreate,
    db: Session = Depends(require_db),
) -> ConsultationSession:
    """Create a new doctor-patient consultation session in PostgreSQL."""
    session_obj = ConsultationSession(
        title=payload.title,
        doctor_language=payload.doctor_language,
        patient_language=payload.patient_language,
    )
    db.add(session_obj)
    db.commit()
    db.refresh(session_obj)
    return session_obj


@router.get(
    "/sessions",
    response_model=list[ConsultationSessionResponse],
    summary="List consultation sessions",
    responses={503: {"model": ErrorResponse}},
)
def list_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(require_db),
) -> list[ConsultationSession]:
    """List consultation sessions ordered from newest to oldest."""
    return list(_list_records(db, ConsultationSession, None, limit, offset))


@router.get(
    "/sessions/{session_id}",
    response_model=ConsultationSessionDetailResponse,
    summary="Get consultation session details",
    responses={404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def get_session_detail(
    session_id: int,
    db: Session = Depends(require_db),
) -> ConsultationSession:
    """Retrieve a consultation session with all associated STT, translation, and TTS records."""
    stmt = (
        select(ConsultationSession)
        .where(ConsultationSession.id == session_id)
        .options(
            selectinload(ConsultationSession.transcriptions),
            selectinload(ConsultationSession.translations),
            selectinload(ConsultationSession.tts_records),
        )
    )
    session_obj = db.scalar(stmt)
    if session_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consultation session {session_id} not found.",
        )
    return session_obj


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a consultation session",
    responses={404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def delete_session(
    session_id: int,
    db: Session = Depends(require_db),
) -> None:
    """Delete a consultation session and its cascading records."""
    session_obj = db.get(ConsultationSession, session_id)
    if session_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consultation session {session_id} not found.",
        )
    db.delete(session_obj)
    db.commit()


@router.get(
    "/history/transcriptions",
    response_model=list[SpeechTranscriptionItem],
    summary="List speech-to-text history",
    responses={503: {"model": ErrorResponse}},
)
def list_transcriptions(
    session_id: Optional[int] = Query(None, description="Filter by consultation session ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(require_db),
) -> list[SpeechTranscription]:
    """List recorded speech-to-text transcriptions."""
    return list(_list_records(db, SpeechTranscription, session_id, limit, offset))


@router.get(
    "/history/translations",
    response_model=list[TranslationHistoryItem],
    summary="List translation history",
    responses={503: {"model": ErrorResponse}},
)
def list_translations(
    session_id: Optional[int] = Query(None, description="Filter by consultation session ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(require_db),
) -> list[TranslationRecord]:
    """List recorded text translations."""
    return list(_list_records(db, TranslationRecord, session_id, limit, offset))


@router.get(
    "/history/tts",
    response_model=list[TTSHistoryItem],
    summary="List text-to-speech history",
    responses={503: {"model": ErrorResponse}},
)
def list_tts_records(
    session_id: Optional[int] = Query(None, description="Filter by consultation session ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(require_db),
) -> list[TextToSpeechRecord]:
    """List recorded text-to-speech synthesis activities."""
    return list(_list_records(db, TextToSpeechRecord, session_id, limit, offset))
