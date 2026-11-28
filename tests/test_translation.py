import asyncio
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import httpx
from sarvamai.core.api_error import ApiError
from sarvamai.types.translation_response import TranslationResponse

from app.core.config import settings
from app.main import app

TOTAL_TESTS = 0
PASSED_TESTS = 0


def log_test(name: str, passed: bool, details: str = ""):
    global TOTAL_TESTS, PASSED_TESTS
    TOTAL_TESTS += 1
    if passed:
        PASSED_TESTS += 1
        print(f"[PASS] {name} {details}")
    else:
        print(f"[FAIL] {name} {details}")


async def run_unit_tests(client: httpx.AsyncClient):
    print("\n--- Part A: Mocked Unit Tests (Validations & Error Handling) ---")

    # 1. Empty text validation
    res = await client.post(
        "/api/translate/text",
        json={"text": "   ", "source_language": "en-IN", "target_language": "hi-IN"},
    )
    passed = res.status_code == 400 and "empty" in res.json().get("detail", "").lower()
    log_test("Empty input text validation", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 2. Text exceeding 2,000 characters
    long_text = "a" * 2001
    res = await client.post(
        "/api/translate/text",
        json={"text": long_text, "source_language": "en-IN", "target_language": "hi-IN"},
    )
    passed = res.status_code == 400 and "exceeds the maximum" in res.json().get("detail", "").lower()
    log_test("Text exceeding 2,000 characters validation", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 3. Unsupported source language
    res = await client.post(
        "/api/translate/text",
        json={"text": "Hello", "source_language": "fr-FR", "target_language": "hi-IN"},
    )
    passed = res.status_code == 400 and "unsupported source language" in res.json().get("detail", "").lower()
    log_test("Unsupported source language validation ('fr-FR')", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 4. Unsupported target language
    res = await client.post(
        "/api/translate/text",
        json={"text": "Hello", "source_language": "en-IN", "target_language": "es-ES"},
    )
    passed = res.status_code == 400 and "unsupported target language" in res.json().get("detail", "").lower()
    log_test("Unsupported target language validation ('es-ES')", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 5. Same source and target language
    res = await client.post(
        "/api/translate/text",
        json={"text": "Hello", "source_language": "en-IN", "target_language": "en-IN"},
    )
    passed = res.status_code == 400 and "cannot be identical" in res.json().get("detail", "").lower()
    log_test("Same source and target language validation", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 6. Missing API key handling
    original_key = settings.SARVAM_API_KEY
    try:
        settings.SARVAM_API_KEY = ""
        res = await client.post(
            "/api/translate/text",
            json={"text": "Where does it hurt?", "source_language": "en-IN", "target_language": "hi-IN"},
        )
        passed = res.status_code == 500 and "not configured" in res.json().get("detail", "").lower()
        log_test("Missing API key error handling", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")
    finally:
        settings.SARVAM_API_KEY = original_key

    # 7. Mocked Sarvam API failure (502 Bad Gateway)
    mock_client = MagicMock()
    mock_client.text.translate = AsyncMock(
        side_effect=ApiError(status_code=500, body={"error": "Internal Sarvam failure"})
    )
    with patch("app.services.translation.get_sarvam_client", return_value=mock_client):
        res = await client.post(
            "/api/translate/text",
            json={"text": "Where does it hurt?", "source_language": "en-IN", "target_language": "hi-IN"},
        )
        passed = res.status_code == 502 and "service encountered an error" in res.json().get("detail", "").lower()
        log_test("Sarvam API failure handling (502 Bad Gateway)", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 8. Mocked Successful English -> Hindi Translation
    mock_success = MagicMock()
    mock_success.text.translate = AsyncMock(
        return_value=TranslationResponse(
            translated_text="आपको दर्द कहाँ हो रहा है?",
            source_language_code="en-IN",
            request_id="mock_req_123"
        )
    )
    with patch("app.services.translation.get_sarvam_client", return_value=mock_success):
        res = await client.post(
            "/api/translate/text",
            json={"text": "Where are you experiencing pain?", "source_language": "en-IN", "target_language": "hi-IN"},
        )
        data = res.json()
        passed = (
            res.status_code == 200
            and data.get("success") is True
            and data.get("translated_text") == "आपको दर्द कहाँ हो रहा है?"
            and data.get("request_id") == "mock_req_123"
        )
        log_test("Mocked English -> Hindi translation", passed, f"(Status: {res.status_code}, Result: {data.get('translated_text')})")

    # 9. Mocked Successful Hindi -> English Translation
    mock_success_hi = MagicMock()
    mock_success_hi.text.translate = AsyncMock(
        return_value=TranslationResponse(
            translated_text="My stomach hurts.",
            source_language_code="hi-IN",
            request_id="mock_req_456"
        )
    )
    with patch("app.services.translation.get_sarvam_client", return_value=mock_success_hi):
        res = await client.post(
            "/api/translate/text",
            json={"text": "मेरे पेट में दर्द हो रहा है।", "source_language": "hi-IN", "target_language": "en-IN"},
        )
        data = res.json()
        passed = (
            res.status_code == 200
            and data.get("success") is True
            and data.get("translated_text") == "My stomach hurts."
            and data.get("request_id") == "mock_req_456"
        )
        log_test("Mocked Hindi -> English translation", passed, f"(Status: {res.status_code}, Result: {data.get('translated_text')})")


async def run_live_tests(client: httpx.AsyncClient):
    print("\n--- Part B: Live Sarvam AI API Tests (Requires Valid SARVAM_API_KEY) ---")
    if not settings.SARVAM_API_KEY or settings.SARVAM_API_KEY == "your_sarvam_api_key_here":
        print("[SKIP] Live tests skipped: SARVAM_API_KEY not found in environment.")
        return

    # 1. Live English -> Hindi
    print("Calling Sarvam live API: English -> Hindi...")
    res = await client.post(
        "/api/translate/text",
        json={
            "text": "Where are you experiencing pain?",
            "source_language": "en-IN",
            "target_language": "hi-IN",
        },
    )
    data = res.json()
    passed = (
        res.status_code == 200
        and data.get("success") is True
        and len(data.get("translated_text", "")) > 0
        and data.get("source_language") == "en-IN"
        and data.get("target_language") == "hi-IN"
        and data.get("request_id") is not None
    )
    print(f"Live EN->HI Response: {data}")
    log_test("Live English -> Hindi translation", passed, f"-> '{data.get('translated_text')}'")

    # 2. Live Hindi -> English
    print("Calling Sarvam live API: Hindi -> English...")
    res = await client.post(
        "/api/translate/text",
        json={
            "text": "मेरे पेट में दर्द हो रहा है।",
            "source_language": "hi-IN",
            "target_language": "en-IN",
        },
    )
    data = res.json()
    passed = (
        res.status_code == 200
        and data.get("success") is True
        and len(data.get("translated_text", "")) > 0
        and data.get("source_language") == "hi-IN"
        and data.get("target_language") == "en-IN"
        and data.get("request_id") is not None
    )
    print(f"Live HI->EN Response: {data}")
    log_test("Live Hindi -> English translation", passed, f"-> '{data.get('translated_text')}'")


async def main():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=" * 70)
        print("RUNNING MILESTONE 3: TEXT TRANSLATION TESTS")
        print("=" * 70)

        await run_unit_tests(client)
        await run_live_tests(client)

        print("\n" + "=" * 70)
        print(f"TRANSLATION TEST SUMMARY: {PASSED_TESTS}/{TOTAL_TESTS} TESTS PASSED")
        print("=" * 70)

        if PASSED_TESTS != TOTAL_TESTS:
            sys.exit(1)
        else:
            sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
