from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ConsultationSession(Base):
    """Represents a doctor-patient consultation session."""

    __tablename__ = "consultation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    doctor_language: Mapped[str] = mapped_column(String(16), nullable=False, default="en-IN")
    patient_language: Mapped[str] = mapped_column(String(16), nullable=False, default="hi-IN")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    transcriptions: Mapped[list["SpeechTranscription"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    translations: Mapped[list["TranslationRecord"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    tts_records: Mapped[list["TextToSpeechRecord"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    prescriptions: Mapped[list["Prescription"]] = relationship(
        "Prescription", back_populates="session", cascade="all, delete-orphan"
    )


class SpeechTranscription(Base):
    """Stores Speech-to-Text (STT) transcription activities."""

    __tablename__ = "speech_transcriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("consultation_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    audio_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    language_code: Mapped[str] = mapped_column(String(16), nullable=False)
    transcribed_text: Mapped[str] = mapped_column(Text, nullable=False)
    request_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped[Optional["ConsultationSession"]] = relationship(back_populates="transcriptions")


class TranslationRecord(Base):
    """Stores text translation activities."""

    __tablename__ = "translations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("consultation_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_language: Mapped[str] = mapped_column(String(16), nullable=False)
    target_language: Mapped[str] = mapped_column(String(16), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)
    request_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped[Optional["ConsultationSession"]] = relationship(back_populates="translations")


class TextToSpeechRecord(Base):
    """Stores Text-to-Speech (TTS) synthesis activities."""

    __tablename__ = "tts_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("consultation_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    language_code: Mapped[str] = mapped_column(String(16), nullable=False)
    speaker: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    audio_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    request_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped[Optional["ConsultationSession"]] = relationship(back_populates="tts_records")


from app.models.prescription import Prescription

__all__ = [
    "ConsultationSession",
    "SpeechTranscription",
    "TranslationRecord",
    "TextToSpeechRecord",
    "Prescription",
]
