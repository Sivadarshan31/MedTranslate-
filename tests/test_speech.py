import asyncio
import io
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import httpx

from app.main import app
from app.core.config import settings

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


async def run_all_tests():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=" * 70)
        print("RUNNING MILESTONE 2: SPEECH-TO-TEXT TESTS")
        print("=" * 70)

        # ---------------------------------------------------------
        # Group 1: Milestone 1 Regression Verification
        # ---------------------------------------------------------
        print("\n--- Group 1: Milestone 1 Regression Checks ---")
        
        # 1.1 Root
        res = await client.get("/")
        log_test("GET /", res.status_code == 200 and res.json().get("status") == "running", f"(Status: {res.status_code})")

        # 1.2 Health
        res = await client.get("/health")
        log_test("GET /health", res.status_code == 200 and res.json().get("status") == "healthy", f"(Status: {res.status_code})")

        # 1.3 Languages
        res = await client.get("/api/languages")
        has_langs = res.status_code == 200 and len(res.json().get("supported_languages", [])) == 2
        log_test("GET /api/languages", has_langs, f"(Status: {res.status_code})")

        # 1.4 OpenAPI /docs check
        res = await client.get("/openapi.json")
        has_stt_path = res.status_code == 200 and "/api/speech-to-text" in res.json().get("paths", {})
        log_test("OpenAPI spec contains /api/speech-to-text", has_stt_path, f"(Status: {res.status_code})")

        # ---------------------------------------------------------
        # Group 2: Error Handling & Validation Tests
        # ---------------------------------------------------------
        print("\n--- Group 2: Validation & Error Handling Tests ---")

        # 2.1 Empty audio file
        empty_path = "tests/audio/empty_audio.wav"
        if os.path.exists(empty_path):
            with open(empty_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("empty_audio.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
            passed = res.status_code == 400 and "empty" in res.json().get("detail", "").lower()
            log_test("Empty audio file validation (0 bytes)", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

        # 2.2 Unsupported language code
        dummy_audio = b"RIFF....WAVEfmt ...."
        res = await client.post(
            "/api/speech-to-text",
            files={"file": ("test.wav", io.BytesIO(dummy_audio), "audio/wav")},
            data={"language_code": "fr-FR"},
        )
        passed = res.status_code == 400 and "unsupported language code" in res.json().get("detail", "").lower()
        log_test("Unsupported language code validation ('fr-FR')", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

        # 2.3 Unsupported audio file format (.txt)
        txt_path = "tests/audio/invalid_file.txt"
        if os.path.exists(txt_path):
            with open(txt_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("invalid_file.txt", f, "text/plain")},
                    data={"language_code": "en-IN"},
                )
            passed = res.status_code == 400 and "unsupported audio format" in res.json().get("detail", "").lower()
            log_test("Unsupported audio format validation ('.txt')", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

        # 2.4 Audio duration exceeding 30-second limit
        long_path = "tests/audio/long_audio.wav"
        if os.path.exists(long_path):
            with open(long_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("long_audio.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
            passed = res.status_code == 400 and "exceeds the maximum allowed limit" in res.json().get("detail", "").lower()
            log_test("Duration limit validation (>30 seconds)", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")

        # 2.5 Missing API key handling
        original_key = settings.SARVAM_API_KEY
        try:
            settings.SARVAM_API_KEY = ""
            with open("tests/audio/doctor_english.wav", "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("doctor_english.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
            passed = res.status_code == 500 and "not configured" in res.json().get("detail", "").lower()
            log_test("Missing API key handling", passed, f"(Status: {res.status_code}, Detail: {res.json().get('detail')})")
        finally:
            settings.SARVAM_API_KEY = original_key

        # ---------------------------------------------------------
        # Group 3: Live Sarvam AI Speech-to-Text Tests
        # ---------------------------------------------------------
        print("\n--- Group 3: Live Sarvam AI Speech-to-Text Execution ---")

        # 3.1 English Doctor Recording: "Where are you experiencing pain?"
        en_audio_path = "tests/audio/doctor_english.wav"
        if os.path.exists(en_audio_path) and settings.SARVAM_API_KEY:
            print("Sending live English audio ('Where are you experiencing pain?')...")
            with open(en_audio_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("doctor_english.wav", f, "audio/wav")},
                    data={"language_code": "en-IN"},
                )
            data = res.json()
            passed = (
                res.status_code == 200
                and data.get("success") is True
                and data.get("original_language") == "en-IN"
                and len(data.get("transcribed_text", "")) > 0
                and data.get("request_id") is not None
            )
            print(f"English STT Result: {data}")
            log_test("Live English Speech-to-Text (en-IN)", passed, f"-> '{data.get('transcribed_text')}'")
        else:
            print("[SKIP] English live test skipped (missing audio or API key)")

        # 3.2 Hindi Patient Recording: "मेरे पेट में दर्द हो रहा है।"
        hi_audio_path = "tests/audio/patient_hindi.wav"
        if os.path.exists(hi_audio_path) and settings.SARVAM_API_KEY:
            print("Sending live Hindi audio ('मेरे पेट में दर्द हो रहा है।')...")
            with open(hi_audio_path, "rb") as f:
                res = await client.post(
                    "/api/speech-to-text",
                    files={"file": ("patient_hindi.wav", f, "audio/wav")},
                    data={"language_code": "hi-IN"},
                )
            data = res.json()
            passed = (
                res.status_code == 200
                and data.get("success") is True
                and data.get("original_language") == "hi-IN"
                and len(data.get("transcribed_text", "")) > 0
                and data.get("request_id") is not None
            )
            print(f"Hindi STT Result: {data}")
            log_test("Live Hindi Speech-to-Text (hi-IN)", passed, f"-> '{data.get('transcribed_text')}'")
        else:
            print("[SKIP] Hindi live test skipped (missing audio or API key)")

        print("\n" + "=" * 70)
        print(f"TEST SUMMARY: {PASSED_TESTS}/{TOTAL_TESTS} TESTS PASSED")
        print("=" * 70)

        if PASSED_TESTS != TOTAL_TESTS:
            sys.exit(1)
        else:
            sys.exit(0)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
