import base64
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx
from sarvamai.core.api_error import ApiError
from sarvamai.types.text_to_speech_response import TextToSpeechResponse

from app.core.config import settings
from app.main import app


async def run_tts_unit_tests():
    """
    100% mocked unit tests for Text-to-Speech:
    Makes ZERO external network calls and consumes ZERO Sarvam API quota.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("\n[UNIT TEST] Text-to-Speech Validations & Mocked Operations")

        # 1. Successful Hindi speech generation (Mocked)
        dummy_audio_hi = b"\xff\xf3\xc0\xc4" + b"dummy_mp3_payload_hi"
        mock_client_hi = MagicMock()
        mock_client_hi.text_to_speech.convert = AsyncMock(
            return_value=TextToSpeechResponse(
                request_id="mock_tts_hi_123",
                audios=[base64.b64encode(dummy_audio_hi).decode("utf-8")],
            )
        )
        with patch("app.services.tts.get_sarvam_client", return_value=mock_client_hi):
            res = await client.post(
                "/api/text-to-speech",
                json={"text": "आपको दर्द कहाँ हो रहा है?", "language_code": "hi-IN"},
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}"
            assert res.headers.get("content-type") == "audio/mpeg"
            assert res.headers.get("x-request-id") == "mock_tts_hi_123"
            assert res.content == dummy_audio_hi
            print("  [PASS] Mocked Hindi speech generation -> 200 OK (audio/mpeg)")

        # 2. Successful English speech generation (Mocked)
        dummy_audio_en = b"\xff\xf3\xc0\xc4" + b"dummy_mp3_payload_en"
        mock_client_en = MagicMock()
        mock_client_en.text_to_speech.convert = AsyncMock(
            return_value=TextToSpeechResponse(
                request_id="mock_tts_en_456",
                audios=[base64.b64encode(dummy_audio_en).decode("utf-8")],
            )
        )
        with patch("app.services.tts.get_sarvam_client", return_value=mock_client_en):
            res = await client.post(
                "/api/text-to-speech",
                json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}"
            assert res.headers.get("content-type") == "audio/mpeg"
            assert res.headers.get("x-request-id") == "mock_tts_en_456"
            assert res.content == dummy_audio_en
            print("  [PASS] Mocked English speech generation -> 200 OK (audio/mpeg)")

        # 3. Empty text validation
        res = await client.post(
            "/api/text-to-speech",
            json={"text": "   ", "language_code": "hi-IN"},
        )
        assert res.status_code == 400
        assert "empty" in res.json().get("detail", "").lower()
        print("  [PASS] Empty text validation -> 400 Bad Request")

        # 4. Text exceeding 2,500 characters
        long_text = "a" * 2501
        res = await client.post(
            "/api/text-to-speech",
            json={"text": long_text, "language_code": "en-IN"},
        )
        assert res.status_code == 400
        assert "exceeds maximum allowed limit" in res.json().get("detail", "").lower()
        print("  [PASS] Text length limit (>2,500 chars) -> 400 Bad Request")

        # 5. Unsupported language
        res = await client.post(
            "/api/text-to-speech",
            json={"text": "Where are you hurting?", "language_code": "fr-FR"},
        )
        assert res.status_code == 400
        assert "unsupported language code" in res.json().get("detail", "").lower()
        print("  [PASS] Unsupported language code ('fr-FR') -> 400 Bad Request")

        # 6. Missing API key
        original_key = settings.SARVAM_API_KEY
        try:
            settings.SARVAM_API_KEY = ""
            res = await client.post(
                "/api/text-to-speech",
                json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
            )
            assert res.status_code == 500
            assert "not configured" in res.json().get("detail", "").lower()
            print("  [PASS] Missing API key handling -> 500 Internal Server Error")
        finally:
            settings.SARVAM_API_KEY = original_key

        # 7. Sarvam API failure (502 Bad Gateway)
        mock_client_err = MagicMock()
        mock_client_err.text_to_speech.convert = AsyncMock(
            side_effect=ApiError(status_code=500, body={"error": "Internal TTS failure"})
        )
        with patch("app.services.tts.get_sarvam_client", return_value=mock_client_err):
            res = await client.post(
                "/api/text-to-speech",
                json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
            )
            assert res.status_code == 502
            assert "service encountered an error" in res.json().get("detail", "").lower()
            print("  [PASS] Sarvam API failure handling -> 502 Bad Gateway")

        # 8. Invalid or empty audio response
        mock_client_empty = MagicMock()
        mock_client_empty.text_to_speech.convert = AsyncMock(
            return_value=TextToSpeechResponse(request_id="req_empty", audios=[])
        )
        with patch("app.services.tts.get_sarvam_client", return_value=mock_client_empty):
            res = await client.post(
                "/api/text-to-speech",
                json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
            )
            assert res.status_code == 502
            assert "empty audio response" in res.json().get("detail", "").lower()
            print("  [PASS] Empty audio response handling -> 502 Bad Gateway")
