import asyncio
import base64
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import httpx
from sarvamai.core.api_error import ApiError
from sarvamai.types.text_to_speech_response import TextToSpeechResponse

from app.core.config import settings
from app.main import app

TOTAL_TESTS = 0
PASSED_TESTS = 0


def log_test(name: str, passed: bool, details: str = ""):
    global TOTAL_TESTS, PASSED_TESTS
    TOTAL_TESTS += 1
    if passed:
        PASSED_TESTS += 1
        print(f"  [PASS] {name} {details}")
    else:
        print(f"  [FAIL] {name} {details}")


async def run_tts_unit_tests(client: httpx.AsyncClient):
    print("\n--- Part A: Mocked Unit Tests (Validations & Error Handling) ---")
    print("These tests make zero external network calls and consume zero Sarvam API quota.")

    # 1. Successful Hindi speech generation (Mocked - includes user string "आप कैसे हैं?")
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
            json={"text": "आप कैसे हैं?", "language_code": "hi-IN"},
        )
        passed = (
            res.status_code == 200
            and res.headers.get("content-type") == "audio/mpeg"
            and res.headers.get("x-request-id") == "mock_tts_hi_123"
            and res.content == dummy_audio_hi
        )
        log_test("Successful Hindi speech generation (mocked 'आप कैसे हैं?')", passed, f"(Status: {res.status_code}, Bytes: {len(res.content)})")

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
        passed = (
            res.status_code == 200
            and res.headers.get("content-type") == "audio/mpeg"
            and res.headers.get("x-request-id") == "mock_tts_en_456"
            and res.content == dummy_audio_en
        )
        log_test("Successful English speech generation (mocked)", passed, f"(Status: {res.status_code}, Bytes: {len(res.content)})")

    # 3. Empty text validation
    res = await client.post(
        "/api/text-to-speech",
        json={"text": "   ", "language_code": "hi-IN"},
    )
    passed = res.status_code == 400 and "empty" in res.json().get("detail", "").lower()
    log_test("Empty text validation", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 4. Text exceeding 2,500 characters
    long_text = "a" * 2501
    res = await client.post(
        "/api/text-to-speech",
        json={"text": long_text, "language_code": "en-IN"},
    )
    passed = res.status_code == 400 and "exceeds maximum allowed limit" in res.json().get("detail", "").lower()
    log_test("Text exceeding 2,500 characters validation", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 5. Unsupported language
    res = await client.post(
        "/api/text-to-speech",
        json={"text": "Where are you hurting?", "language_code": "fr-FR"},
    )
    passed = res.status_code == 400 and "unsupported language code" in res.json().get("detail", "").lower()
    log_test("Unsupported language code validation ('fr-FR')", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 6. Missing API key
    original_key = settings.SARVAM_API_KEY
    try:
        settings.SARVAM_API_KEY = ""
        res = await client.post(
            "/api/text-to-speech",
            json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
        )
        passed = res.status_code == 500 and "not configured" in res.json().get("detail", "").lower()
        log_test("Missing API key error handling", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")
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
        passed = res.status_code == 502 and "service encountered an error" in res.json().get("detail", "").lower()
        log_test("Sarvam API failure handling (502 Bad Gateway)", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

    # 8. Invalid or empty audio response
    # 8a. Empty list
    mock_client_empty = MagicMock()
    mock_client_empty.text_to_speech.convert = AsyncMock(
        return_value=TextToSpeechResponse(request_id="req_empty", audios=[])
    )
    with patch("app.services.tts.get_sarvam_client", return_value=mock_client_empty):
        res = await client.post(
            "/api/text-to-speech",
            json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
        )
        passed = res.status_code == 502 and "empty audio response" in res.json().get("detail", "").lower()
        log_test("Empty audio response handling (empty list -> 502)", passed, f"(Status: {res.status_code})")

    # 8b. Invalid base64
    mock_client_b64err = MagicMock()
    mock_client_b64err.text_to_speech.convert = AsyncMock(
        return_value=TextToSpeechResponse(request_id="req_corrupt", audios=["!!!invalid_base64!!!"])
    )
    with patch("app.services.tts.get_sarvam_client", return_value=mock_client_b64err):
        res = await client.post(
            "/api/text-to-speech",
            json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
        )
        passed = res.status_code == 502 and "failed to decode" in res.json().get("detail", "").lower()
        log_test("Corrupted base64 audio response handling -> 502", passed, f"(Status: {res.status_code})")

    # 10. Invalid character input validation (no language characters)
    # 10a. Hindi request with corrupted/punctuation-only text ("???? ??? ??")
    res_hi_corrupted = await client.post(
        "/api/text-to-speech",
        json={"text": "???? ??? ??", "language_code": "hi-IN"},
    )
    passed_hi_corrupted = (
        res_hi_corrupted.status_code == 400
        and "at least one character from the allowed languages" in res_hi_corrupted.json().get("detail", "").lower()
    )
    log_test("Invalid Hindi text without Devanagari characters ('???? ??? ??')", passed_hi_corrupted, f"(Status: {res_hi_corrupted.status_code})")

    # 10b. Hindi request with English-only text
    res_hi_en = await client.post(
        "/api/text-to-speech",
        json={"text": "Only English words here", "language_code": "hi-IN"},
    )
    passed_hi_en = (
        res_hi_en.status_code == 400
        and "at least one character from the allowed languages" in res_hi_en.json().get("detail", "").lower()
    )
    log_test("Invalid Hindi text with English-only characters", passed_hi_en, f"(Status: {res_hi_en.status_code})")

    # 10c. English request with Hindi-only text
    res_en_hi = await client.post(
        "/api/text-to-speech",
        json={"text": "आप कैसे हैं?", "language_code": "en-IN"},
    )
    passed_en_hi = (
        res_en_hi.status_code == 400
        and "at least one character from the allowed languages" in res_en_hi.json().get("detail", "").lower()
    )
    log_test("Invalid English text with Hindi-only characters", passed_en_hi, f"(Status: {res_en_hi.status_code})")


async def run_tts_live_tests(client: httpx.AsyncClient):
    print("\n--- Part B: Live Sarvam AI API Tests (Requires Valid SARVAM_API_KEY) ---")
    if not settings.SARVAM_API_KEY or settings.SARVAM_API_KEY == "your_sarvam_api_key_here":
        print("  [SKIP] Live tests skipped: SARVAM_API_KEY not found in environment.")
        return

    # 1. Live Hindi TTS (kavya_hi_conversational) with "आप कैसे हैं?"
    print("  Calling Sarvam live API: Hindi Text-to-Speech (kavya_hi_conversational) for 'आप कैसे हैं?'...")
    res_hi = await client.post(
        "/api/text-to-speech",
        json={"text": "आप कैसे हैं?", "language_code": "hi-IN"},
    )
    passed_hi = (
        res_hi.status_code == 200
        and res_hi.headers.get("content-type") == "audio/mpeg"
        and len(res_hi.content) > 1000
        and res_hi.content[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"ID")
    )
    log_test(
        "Live Hindi TTS (hi-IN, kavya_hi_conversational, 'आप कैसे हैं?')",
        passed_hi,
        f"(Status: {res_hi.status_code}, Bytes: {len(res_hi.content)}, X-Request-ID: {res_hi.headers.get('x-request-id')})"
    )

    # 2. Live English TTS (simran_en_customer)
    print("  Calling Sarvam live API: English Text-to-Speech (simran_en_customer)...")
    res_en = await client.post(
        "/api/text-to-speech",
        json={"text": "Where are you experiencing pain?", "language_code": "en-IN"},
    )
    passed_en = (
        res_en.status_code == 200
        and res_en.headers.get("content-type") == "audio/mpeg"
        and len(res_en.content) > 1000
        and res_en.content[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"ID")
    )
    log_test(
        "Live English TTS (en-IN, simran_en_customer)",
        passed_en,
        f"(Status: {res_en.status_code}, Bytes: {len(res_en.content)}, X-Request-ID: {res_en.headers.get('x-request-id')})"
    )


async def main():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=" * 70)
        print("RUNNING MILESTONE 4: TEXT-TO-SPEECH (TTS) TESTS")
        print("=" * 70)

        await run_tts_unit_tests(client)
        await run_tts_live_tests(client)

        print("\n" + "=" * 70)
        print(f"TTS TEST SUMMARY: {PASSED_TESTS}/{TOTAL_TESTS} TESTS PASSED")
        print("=" * 70)

        if PASSED_TESTS != TOTAL_TESTS:
            sys.exit(1)
        else:
            sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
