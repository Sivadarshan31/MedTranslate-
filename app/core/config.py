from typing import Union
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration managed with Pydantic Settings.
    Reads values from environment variables or .env file.
    """
    APP_NAME: str = "MediTranslate"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Database configuration (PostgreSQL)
    DATABASE_URL: str = ""

    # Sarvam AI API credentials & settings
    SARVAM_API_KEY: str = ""
    SARVAM_STT_MODEL: str = "saaras:v4"
    MAX_AUDIO_DURATION_SECONDS: float = 30.0

    # Sarvam AI Translation settings
    SARVAM_TRANSLATION_MODEL: str = "sarvam-translate:v1"
    MAX_TRANSLATION_TEXT_LENGTH: int = 2000

    # Sarvam AI Text-to-Speech settings
    SARVAM_TTS_MODEL: str = "bulbul:v4-flash"
    SARVAM_TTS_SPEAKER_HI: str = "kavya_hi_conversational"
    SARVAM_TTS_SPEAKER_EN: str = "simran_en_customer"
    MAX_TTS_TEXT_LENGTH: int = 2500

    # Ollama AI Prescription Generation settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:1.5b"
    OLLAMA_TIMEOUT_SECONDS: float = 30.0
    MAX_PRESCRIPTION_TEXT_LENGTH: int = 4000

    # Allowed CORS origins
    CORS_ORIGINS: Union[list[str], str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Returns CORS origins as a list of strings."""
        if isinstance(self.CORS_ORIGINS, str):
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        return self.CORS_ORIGINS


settings = Settings()
