import asyncio
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx
from app.core.config import settings
from app.main import app

AUDIO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../audio"))


def is_valid_sarvam_key(key: str) -> bool:
    """Checks if a valid, non-placeholder API key is set."""
    if not key or not key.strip():
        return False
    clean = key.strip().lower()
    return clean != "your_sarvam_api_key_here" and not clean.startswith("placeholder")


async def run_live_sarvam_tests():
    """
    Live integration test suite:
    Makes real API calls to Sarvam AI. Requires valid SARVAM_API_KEY.
    """
    print("\n" + "=" * 70)
    print("LIVE INTEGRATION TESTS: SARVAM AI (LIVE NETWORK CALLS)")
    print("=" * 70)

    api_key = settings.SARVAM_API_KEY
    if not is_valid_sarvam_key(api_key):
        print("\n[NOTICE] SARVAM_API_KEY is not configured or contains placeholder.")
        print("[NOTICE] Skipping live tests without error. Set a valid SARVAM_API_KEY in .env to run.")
        print("=" * 70)
        return True

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        all_passed = True

        # ---------------------------------------------------------------------
        # 1. Live English Audio -> English Transcription
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 1] English Audio -> English Transcription (en-IN)")
        en_audio_path = os.path.join(AUDIO_DIR, "doctor_english.wav")
        if not os.path.exists(en_audio_path):
            print(f"  [ERROR] Audio file not found at {en_audio_path}")
            return False

        with open(en_audio_path, "rb") as f:
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("doctor_english.wav", f, "audio/wav")},
                data={"language_code": "en-IN"},
            )
        data = res.json()
        passed_en_stt = (
            res.status_code == 200
            and data.get("success") is True
            and data.get("original_language") == "en-IN"
            and len(data.get("transcribed_text", "")) > 0
            and data.get("request_id") is not None
        )
        if passed_en_stt:
            print(f"  [PASS] Transcribed text: '{data.get('transcribed_text')}'")
            print(f"         Request ID: {data.get('request_id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Response: {data}")
            all_passed = False

        # ---------------------------------------------------------------------
        # 2. Live Hindi Audio -> Hindi Transcription
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 2] Hindi Audio -> Hindi Transcription (hi-IN)")
        hi_audio_path = os.path.join(AUDIO_DIR, "patient_hindi.wav")
        if not os.path.exists(hi_audio_path):
            print(f"  [ERROR] Audio file not found at {hi_audio_path}")
            return False

        with open(hi_audio_path, "rb") as f:
            res = await client.post(
                "/api/speech-to-text",
                files={"file": ("patient_hindi.wav", f, "audio/wav")},
                data={"language_code": "hi-IN"},
            )
        data = res.json()
        passed_hi_stt = (
            res.status_code == 200
            and data.get("success") is True
            and data.get("original_language") == "hi-IN"
            and len(data.get("transcribed_text", "")) > 0
            and data.get("request_id") is not None
        )
        if passed_hi_stt:
            print(f"  [PASS] Transcribed text: '{data.get('transcribed_text')}'")
            print(f"         Request ID: {data.get('request_id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Response: {data}")
            all_passed = False

        # ---------------------------------------------------------------------
        # 3. Live English Text -> Hindi Translation
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 3] English Text -> Hindi Translation (en-IN -> hi-IN)")
        res = await client.post(
            "/api/translate/text",
            json={
                "text": "Where are you experiencing pain?",
                "source_language": "en-IN",
                "target_language": "hi-IN",
            },
        )
        data = res.json()
        passed_en_trans = (
            res.status_code == 200
            and data.get("success") is True
            and len(data.get("translated_text", "")) > 0
            and data.get("source_language") == "en-IN"
            and data.get("target_language") == "hi-IN"
            and data.get("request_id") is not None
        )
        if passed_en_trans:
            print(f"  [PASS] Translated text: '{data.get('translated_text')}'")
            print(f"         Request ID: {data.get('request_id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Response: {data}")
            all_passed = False

        # ---------------------------------------------------------------------
        # 4. Live Hindi Text -> English Translation
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 4] Hindi Text -> English Translation (hi-IN -> en-IN)")
        res = await client.post(
            "/api/translate/text",
            json={
                "text": "मेरे पेट में दर्द हो रहा है।",
                "source_language": "hi-IN",
                "target_language": "en-IN",
            },
        )
        data = res.json()
        passed_hi_trans = (
            res.status_code == 200
            and data.get("success") is True
            and len(data.get("translated_text", "")) > 0
            and data.get("source_language") == "hi-IN"
            and data.get("target_language") == "en-IN"
            and data.get("request_id") is not None
        )
        if passed_hi_trans:
            print(f"  [PASS] Translated text: '{data.get('translated_text')}'")
            print(f"         Request ID: {data.get('request_id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Response: {data}")
            all_passed = False

        # ---------------------------------------------------------------------
        # 5. Live Hindi Text -> Hindi Audio (TTS)
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 5] Hindi Text -> Audio Synthesis (hi-IN, kavya_hi_conversational)")
        res = await client.post(
            "/api/text-to-speech",
            json={
                "text": "आपको दर्द कहाँ हो रहा है?",
                "language_code": "hi-IN",
            },
        )
        passed_hi_tts = (
            res.status_code == 200
            and res.headers.get("content-type") == "audio/mpeg"
            and len(res.content) > 1000
        )
        if passed_hi_tts:
            print(f"  [PASS] Synthesized MP3 audio bytes: {len(res.content)}")
            print(f"         X-Request-ID: {res.headers.get('x-request-id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Headers: {res.headers}")
            all_passed = False

        # ---------------------------------------------------------------------
        # 6. Live English Text -> English Audio (TTS)
        # ---------------------------------------------------------------------
        print("\n[LIVE TEST 6] English Text -> Audio Synthesis (en-IN, simran_en_customer)")
        res = await client.post(
            "/api/text-to-speech",
            json={
                "text": "Where are you experiencing pain?",
                "language_code": "en-IN",
            },
        )
        passed_en_tts = (
            res.status_code == 200
            and res.headers.get("content-type") == "audio/mpeg"
            and len(res.content) > 1000
        )
        if passed_en_tts:
            print(f"  [PASS] Synthesized MP3 audio bytes: {len(res.content)}")
            print(f"         X-Request-ID: {res.headers.get('x-request-id')}")
        else:
            print(f"  [FAIL] Status: {res.status_code}, Headers: {res.headers}")
            all_passed = False

        print("\n" + "=" * 70)
        if all_passed:
            print("ALL 6 LIVE INTEGRATION TESTS COMPLETED SUCCESSFULLY!")
        else:
            print("SOME LIVE INTEGRATION TESTS FAILED.")
        print("=" * 70)
        return all_passed


if __name__ == "__main__":
    success = asyncio.run(run_live_sarvam_tests())
    sys.exit(0 if success else 1)
