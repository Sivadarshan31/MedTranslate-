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


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="Detailed error explanation", examples=["Audio duration exceeds the 30-second limit."])


__all__ = [
    "RootResponse",
    "HealthResponse",
    "LanguageItem",
    "LanguageListResponse",
    "SpeechToTextResponse",
    "TextTranslationRequest",
    "TextTranslationResponse",
    "TextToSpeechRequest",
    "ErrorResponse",
]
