import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx
from sarvamai.core.api_error import ApiError
from sarvamai.types.translation_response import TranslationResponse

from app.core.config import settings
from app.main import app


async def run_translation_unit_tests():
    """
    100% mocked unit tests for Text Translation:
    Makes ZERO external network calls and consumes ZERO Sarvam API quota.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("\n[UNIT TEST] Text Translation Validations & Mocked Operations")

        # 1. Mocked English -> Hindi Translation Success
        mock_success_en_hi = MagicMock()
        mock_success_en_hi.text.translate = AsyncMock(
            return_value=TranslationResponse(
                translated_text="आपको दर्द कहाँ हो रहा है?",
                source_language_code="en-IN",
                request_id="mock_translate_req_001",
            )
        )
        with patch("app.services.translation.get_sarvam_client", return_value=mock_success_en_hi):
            res = await client.post(
                "/api/translate/text",
                json={
                    "text": "Where are you experiencing pain?",
                    "source_language": "en-IN",
                    "target_language": "hi-IN",
                },
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
            data = res.json()
            assert data["success"] is True
            assert data["translated_text"] == "आपको दर्द कहाँ हो रहा है?"
            assert data["source_language"] == "en-IN"
            assert data["target_language"] == "hi-IN"
            assert data["request_id"] == "mock_translate_req_001"
            print("  [PASS] Mocked English -> Hindi translation -> 200 OK")

        # 2. Mocked Hindi -> English Translation Success
        mock_success_hi_en = MagicMock()
        mock_success_hi_en.text.translate = AsyncMock(
            return_value=TranslationResponse(
                translated_text="My stomach hurts.",
                source_language_code="hi-IN",
                request_id="mock_translate_req_002",
            )
        )
        with patch("app.services.translation.get_sarvam_client", return_value=mock_success_hi_en):
            res = await client.post(
                "/api/translate/text",
                json={
                    "text": "मेरे पेट में दर्द हो रहा है।",
                    "source_language": "hi-IN",
                    "target_language": "en-IN",
                },
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
            data = res.json()
            assert data["success"] is True
            assert data["translated_text"] == "My stomach hurts."
            assert data["source_language"] == "hi-IN"
            assert data["target_language"] == "en-IN"
            assert data["request_id"] == "mock_translate_req_002"
            print("  [PASS] Mocked Hindi -> English translation -> 200 OK")

        # 3. Empty text validation (whitespace / empty string)
        res = await client.post(
            "/api/translate/text",
            json={"text": "   ", "source_language": "en-IN", "target_language": "hi-IN"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "empty" in res.json().get("detail", "").lower()
        print("  [PASS] Empty text validation -> 400 Bad Request")

        # 4. Text exceeding 2,000 characters validation
        long_text = "Medical notes " * 200  # > 2,000 chars
        res = await client.post(
            "/api/translate/text",
            json={"text": long_text, "source_language": "en-IN", "target_language": "hi-IN"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "exceeds the maximum" in res.json().get("detail", "").lower()
        print("  [PASS] Text length limit (>2,000 chars) -> 400 Bad Request")

        # 5. Unsupported source language validation
        res = await client.post(
            "/api/translate/text",
            json={"text": "Hello", "source_language": "fr-FR", "target_language": "hi-IN"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "unsupported source language" in res.json().get("detail", "").lower()
        print("  [PASS] Unsupported source language ('fr-FR') -> 400 Bad Request")

        # 6. Unsupported target language validation
        res = await client.post(
            "/api/translate/text",
            json={"text": "Hello", "source_language": "en-IN", "target_language": "es-ES"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "unsupported target language" in res.json().get("detail", "").lower()
        print("  [PASS] Unsupported target language ('es-ES') -> 400 Bad Request")

        # 7. Same source and target language validation
        res = await client.post(
            "/api/translate/text",
            json={"text": "Hello", "source_language": "en-IN", "target_language": "en-IN"},
        )
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        assert "cannot be identical" in res.json().get("detail", "").lower()
        print("  [PASS] Identical source & target language -> 400 Bad Request")

        # 8. Missing API key handling
        original_key = settings.SARVAM_API_KEY
        try:
            settings.SARVAM_API_KEY = ""
            res = await client.post(
                "/api/translate/text",
                json={"text": "Doctor checkup", "source_language": "en-IN", "target_language": "hi-IN"},
            )
            assert res.status_code == 500, f"Expected 500, got {res.status_code}"
            assert "not configured" in res.json().get("detail", "").lower()
            print("  [PASS] Missing API key handling -> 500 Internal Server Error")
        finally:
            settings.SARVAM_API_KEY = original_key

        # 9. Sarvam API failure handling (502 Bad Gateway)
        mock_fail = MagicMock()
        mock_fail.text.translate = AsyncMock(
            side_effect=ApiError(status_code=500, body={"error": "Sarvam server error"})
        )
        with patch("app.services.translation.get_sarvam_client", return_value=mock_fail):
            res = await client.post(
                "/api/translate/text",
                json={"text": "Doctor checkup", "source_language": "en-IN", "target_language": "hi-IN"},
            )
            assert res.status_code == 502, f"Expected 502, got {res.status_code}"
            assert "service encountered an error" in res.json().get("detail", "").lower()
            print("  [PASS] Sarvam API failure handling -> 502 Bad Gateway")

        # 10. Network error/timeout handling (502 Bad Gateway)
        mock_net = MagicMock()
        mock_net.text.translate = AsyncMock(
            side_effect=httpx.ConnectTimeout("Network connection timed out")
        )
        with patch("app.services.translation.get_sarvam_client", return_value=mock_net):
            res = await client.post(
                "/api/translate/text",
                json={"text": "Doctor checkup", "source_language": "en-IN", "target_language": "hi-IN"},
            )
            assert res.status_code == 502, f"Expected 502, got {res.status_code}"
            assert "network error" in res.json().get("detail", "").lower()
            print("  [PASS] Network timeout/error handling -> 502 Bad Gateway")


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_translation_unit_tests())
