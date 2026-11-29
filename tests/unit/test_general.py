import os
import sys
from unittest.mock import patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx

import app.database as db_module
from app.database import get_db
from app.main import app


async def run_general_tests():
    """
    Tests general endpoints from Milestone 1:
    - GET /
    - GET /health
    - GET /api/languages
    - GET /openapi.json
    - Database fallback when unconfigured
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("\n[UNIT TEST] General Endpoints & Configuration Checks")

        # 1. Root endpoint
        res = await client.get("/")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        assert res.json() == {"message": "Welcome to MediTranslate API", "status": "running"}
        print("  [PASS] GET / -> 200 OK (Root status verified)")

        # 2. Health check endpoint
        res = await client.get("/health")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        assert res.json() == {"status": "healthy"}
        print("  [PASS] GET /health -> 200 OK (Health verified)")

        # 3. Supported languages endpoint
        res = await client.get("/api/languages")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        data = res.json()
        assert "supported_languages" in data
        assert len(data["supported_languages"]) == 2
        assert any(lang["code"] == "en" for lang in data["supported_languages"])
        assert any(lang["code"] == "hi" for lang in data["supported_languages"])
        print("  [PASS] GET /api/languages -> 200 OK (Languages metadata verified)")

        # 4. OpenAPI Specification
        res = await client.get("/openapi.json")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        spec = res.json()
        assert spec.get("info", {}).get("title") == "MediTranslate"
        assert "/api/speech-to-text" in spec.get("paths", {})
        assert "/api/translate/text" in spec.get("paths", {})
        assert "/api/text-to-speech" in spec.get("paths", {})
        assert "/api/prescription/generate" in spec.get("paths", {})
        print("  [PASS] GET /openapi.json -> 200 OK (Schema contains STT, Translation, TTS, and Prescription paths)")

        # 5. Database graceful fallback when unconfigured
        with patch.object(db_module, "SessionLocal", None):
            db_gen = get_db()
            db_session = next(db_gen)
            assert db_session is None, "Expected None session when DB is unconfigured"
        print("  [PASS] Database fallback verified without active DB connection")


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_general_tests())
