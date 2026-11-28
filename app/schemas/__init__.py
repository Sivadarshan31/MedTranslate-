from typing import Optional
from pydantic import BaseModel, Field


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


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="Detailed error explanation", examples=["Audio duration exceeds the 30-second limit."])


__all__ = [
    "RootResponse",
    "HealthResponse",
    "LanguageItem",
    "LanguageListResponse",
    "SpeechToTextResponse",
    "ErrorResponse",
]
