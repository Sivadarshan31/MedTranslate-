from pydantic import BaseModel, Field


class RootResponse(BaseModel):
    message: str = Field(..., description="Status message", examples=["Welcome to MediTranslate API"])
    status: str = Field(..., description="Service status", examples=["running"])


class HealthResponse(BaseModel):
    status: str = Field(..., description="Health status", examples=["healthy"])


class LanguageItem(BaseModel):
    code: str = Field(..., description="ISO 639-1 language code", examples=["en"])
    name: str = Field(..., description="Language display name", examples=["English"])


class LanguageListResponse(BaseModel):
    supported_languages: list[LanguageItem] = Field(..., description="List of supported languages")


__all__ = [
    "RootResponse",
    "HealthResponse",
    "LanguageItem",
    "LanguageListResponse",
]
