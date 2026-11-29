from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RootResponse(BaseModel):
    message: str = Field(..., description="Status message", examples=["Welcome to MediTranslate API"])
    status: str = Field(..., description="Service status", examples=["running"])


class HealthResponse(BaseModel):
    status: str = Field(..., description="Health status", examples=["healthy"])


class LanguageItem(BaseModel):
    code: str = Field(..., description="ISO language code", examples=["en", "en-IN"])
    name: str = Field(..., description="Language display name", examples=["English"])


class LanguageListResponse(BaseModel):
    supported_languages: list[LanguageItem] = Field(..., description="List of supported languages")


class SpeechToTextResponse(BaseModel):
    success: bool = Field(True, description="Indicates whether the transcription succeeded", examples=[True])
    original_language: str = Field(..., description="Language code used for transcription", examples=["hi-IN"])
    transcribed_text: str = Field(..., description="Recognized speech text", examples=["मेरे पेट में दर्द हो रहा है।"])
    request_id: Optional[str] = Field(None, description="Sarvam AI request ID", examples=["20261128_80fa90a4..."])


class TextTranslationRequest(BaseModel):
    text: str = Field(
        ...,
        description="Text to be translated (1 - 2,000 characters)",
        examples=["Where are you experiencing pain?"]
    )
    source_language: str = Field(
        ...,
        description="Source language code ('en-IN' or 'hi-IN')",
        examples=["en-IN"]
    )
    target_language: str = Field(
        ...,
        description="Target language code ('en-IN' or 'hi-IN')",
        examples=["hi-IN"]
    )
    session_id: Optional[int] = Field(
        None,
        description="Optional consultation session ID to associate this translation with",
        examples=[1],
    )


class TextTranslationResponse(BaseModel):
    success: bool = Field(True, description="Indicates whether translation succeeded", examples=[True])
    original_text: str = Field(..., description="Original input text", examples=["Where are you experiencing pain?"])
    translated_text: str = Field(..., description="Translated text", examples=["आपको दर्द कहाँ हो रहा है?"])
    source_language: str = Field(..., description="Source language code", examples=["en-IN"])
    target_language: str = Field(..., description="Target language code", examples=["hi-IN"])
    request_id: Optional[str] = Field(None, description="Sarvam AI request ID", examples=["20261128_7e9de8af..."])


class TextToSpeechRequest(BaseModel):
    text: str = Field(
        ...,
        description="Text to convert into speech (1 - 2,500 characters)",
        examples=["आपको दर्द कहाँ हो रहा है?"]
    )
    language_code: str = Field(
        ...,
        description="Language code: 'hi-IN' (Hindi) or 'en-IN' (English)",
        examples=["hi-IN"]
    )
    session_id: Optional[int] = Field(
        None,
        description="Optional consultation session ID to associate this TTS activity with",
        examples=[1],
    )


class DatabaseHealthResponse(BaseModel):
    status: str = Field(..., description="Database connectivity status", examples=["connected"])
    database: str = Field(..., description="Database dialect", examples=["postgresql"])


class ConsultationSessionCreate(BaseModel):
    title: Optional[str] = Field(None, max_length=255, description="Optional consultation title")
    doctor_language: str = Field("en-IN", max_length=16, description="Doctor language code")
    patient_language: str = Field("hi-IN", max_length=16, description="Patient language code")


class SpeechTranscriptionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: Optional[int] = None
    filename: str
    content_type: Optional[str] = None
    audio_size_bytes: int
    language_code: str
    transcribed_text: str
    request_id: Optional[str] = None
    created_at: datetime


class TranslationHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: Optional[int] = None
    source_language: str
    target_language: str
    original_text: str
    translated_text: str
    request_id: Optional[str] = None
    created_at: datetime


class TTSHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: Optional[int] = None
    language_code: str
    speaker: Optional[str] = None
    input_text: str
    audio_size_bytes: int
    request_id: Optional[str] = None
    created_at: datetime


class ConsultationSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: Optional[str] = None
    doctor_language: str
    patient_language: str
    created_at: datetime


class ConsultationSessionDetailResponse(ConsultationSessionResponse):
    transcriptions: list[SpeechTranscriptionItem] = Field(default_factory=list)
    translations: list[TranslationHistoryItem] = Field(default_factory=list)
    tts_records: list[TTSHistoryItem] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="Detailed error explanation", examples=["Audio duration exceeds the 30-second limit."])


from app.schemas.prescription import (
    MedicationItem,
    PrescriptionApproveRequest,
    PrescriptionGenerateRequest,
    PrescriptionListResponse,
    PrescriptionRejectRequest,
    PrescriptionResponse,
)


__all__ = [
    "RootResponse",
    "HealthResponse",
    "DatabaseHealthResponse",
    "LanguageItem",
    "LanguageListResponse",
    "SpeechToTextResponse",
    "TextTranslationRequest",
    "TextTranslationResponse",
    "TextToSpeechRequest",
    "ConsultationSessionCreate",
    "ConsultationSessionResponse",
    "ConsultationSessionDetailResponse",
    "SpeechTranscriptionItem",
    "TranslationHistoryItem",
    "TTSHistoryItem",
    "ErrorResponse",
    "MedicationItem",
    "PrescriptionGenerateRequest",
    "PrescriptionApproveRequest",
    "PrescriptionRejectRequest",
    "PrescriptionResponse",
    "PrescriptionListResponse",
]
