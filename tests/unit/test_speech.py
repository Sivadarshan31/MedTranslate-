import io
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx
from sarvamai.core.api_error import ApiError
from sarvamai.types.speech_to_text_response import SpeechToTextResponse

from app.core.config import settings
from app.main import app

# Path to test audio files
AUDIO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../audio"))


async def run_speech_unit_tests():
    """
    100% mocked unit tests for Speech-to-Text:
    Makes ZERO external network calls and consumes ZERO Sarvam API quota.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("\n[UNIT TEST] Speech-to-Text Validations & Mocked Operations")

        # 1. Mocked STT Success
        mock_client = MagicMock()
        mock_client.speech_to_text.transcribe = AsyncMock(
            return_value=SpeechToTextResponse(
                transcript="Where are you experiencing pain?",
                language_code="en-IN",
                request_id="mock_stt_req_101",
            )
        )
        dummy_wav = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        with patch("app.services.speech.get_sarvam_client", return_value=mock_client):
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("sample.wav", io.BytesIO(dummy_wav), "audio/wav")},
                data={"language_code": "en-IN"},
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
            data = res.json()
            assert data["success"] is True
            assert data["transcribed_text"] == "Where are you experiencing pain?"
            assert data["original_language"] == "en-IN"
            assert data["request_id"] == "mock_stt_req_101"
            print("  [PASS] Mocked STT success -> 200 OK (Transcribed text & metadata verified)")

        # 2. Empty audio file validation (0 bytes)
        empty_path = os.path.join(AUDIO_DIR, "empty_audio.wav")
        if os.path.exists(empty_path):
            with open(empty_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("empty_audio.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
        else:
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("empty_audio.wav", b"", "audio/wav")},
                data={"language_code": "en-IN"},
            )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "empty" in res.json().get("detail", "").lower()
        print("  [PASS] Empty audio validation -> 400 Bad Request")

        # 3. Audio duration exceeding 30-second limit
        long_path = os.path.join(AUDIO_DIR, "long_audio.wav")
        if os.path.exists(long_path):
            with open(long_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("long_audio.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
            assert res.status_code == 400, f"Expected 400, got {res.status_code}"
            assert "exceeds the maximum" in res.json().get("detail", "").lower()
            print("  [PASS] Audio duration limit (>30s) -> 400 Bad Request")

        # 4. Unsupported language code validation
        res = await client.post(
            "/api/speech-to-text",
            files={"file": ("test.wav", io.BytesIO(dummy_wav), "audio/wav")},
            data={"language_code": "fr-FR"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "unsupported language code" in res.json().get("detail", "").lower()
        print("  [PASS] Unsupported language code ('fr-FR') -> 400 Bad Request")

        # 5. Unsupported audio format validation (.txt)
        txt_path = os.path.join(AUDIO_DIR, "invalid_file.txt")
        if os.path.exists(txt_path):
            with open(txt_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("invalid_file.txt", f, "text/plain")},
                    data={"language_code": "en-IN"},
                )
        else:
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("invalid_file.txt", b"plain text content", "text/plain")},
                data={"language_code": "en-IN"},
            )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "unsupported audio format" in res.json().get("detail", "").lower()
        print("  [PASS] Unsupported audio format ('.txt') -> 400 Bad Request")

        # 6. Missing API key handling
        original_key = settings.SARVAM_API_KEY
        try:
            settings.SARVAM_API_KEY = ""
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("test.wav", io.BytesIO(dummy_wav), "audio/wav")},
                data={"language_code": "en-IN"},
            )
            assert res.status_code == 500, f"Expected 500, got {res.status_code}"
            assert "not configured" in res.json().get("detail", "").lower()
            print("  [PASS] Missing API key handling -> 500 Internal Server Error")
        finally:
            settings.SARVAM_API_KEY = original_key

        # 7. Sarvam API failure handling (502 Bad Gateway)
        mock_fail = MagicMock()
        mock_fail.speech_to_text.transcribe = AsyncMock(
            side_effect=ApiError(status_code=500, body={"error": "Sarvam internal failure"})
        )
        with patch("app.services.speech.get_sarvam_client", return_value=mock_fail):
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("sample.wav", io.BytesIO(dummy_wav), "audio/wav")},
                data={"language_code": "en-IN"},
            )
            assert res.status_code == 502, f"Expected 502, got {res.status_code}"
            assert "service encountered an error" in res.json().get("detail", "").lower()
            print("  [PASS] Sarvam API failure handling -> 502 Bad Gateway")

        # 8. Network timeout / error handling (502 Bad Gateway)
        mock_net = MagicMock()
        mock_net.speech_to_text.transcribe = AsyncMock(
            side_effect=httpx.ConnectTimeout("Connection timed out")
        )
        with patch("app.services.speech.get_sarvam_client", return_value=mock_net):
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("sample.wav", io.BytesIO(dummy_wav), "audio/wav")},
                data={"language_code": "en-IN"},
            )
            assert res.status_code == 502, f"Expected 502, got {res.status_code}"
            assert "network error" in res.json().get("detail", "").lower()
            print("  [PASS] Network timeout/error handling -> 502 Bad Gateway")


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_speech_unit_tests())
