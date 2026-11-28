import asyncio
import json
import os
import sys
import time
import threading
import urllib.request
import uvicorn

from app.main import app

server_instance = None


def run_server():
    global server_instance
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    config = uvicorn.Config(app, host="127.0.0.1", port=8001, log_level="warning")
    config.install_signal_handlers = False
    server_instance = uvicorn.Server(config)
    loop.run_until_complete(server_instance.serve())


def test_endpoints():
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()

    # Wait for server to spin up
    base_url = "http://127.0.0.1:8001"
    for _ in range(50):
        try:
            with urllib.request.urlopen(f"{base_url}/health", timeout=1) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.1)
    else:
        print("FAIL: Server failed to start within timeout.")
        sys.exit(1)

    passed_all = True

    # Test 1: GET /
    print("\n[TEST 1] GET /")
    try:
        with urllib.request.urlopen(f"{base_url}/", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            print(f"Status Code: {resp.status}")
            print(f"Response: {data}")
            expected = {"message": "Welcome to MediTranslate API", "status": "running"}
            assert resp.status == 200, f"Expected 200, got {resp.status}"
            assert data == expected, f"Expected {expected}, got {data}"
            print(">>> PASS: Root endpoint verified.")
    except Exception as e:
        print(f">>> FAIL: Root endpoint error: {e}")
        passed_all = False

    # Test 2: GET /health
    print("\n[TEST 2] GET /health")
    try:
        with urllib.request.urlopen(f"{base_url}/health", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            print(f"Status Code: {resp.status}")
            print(f"Response: {data}")
            expected = {"status": "healthy"}
            assert resp.status == 200, f"Expected 200, got {resp.status}"
            assert data == expected, f"Expected {expected}, got {data}"
            print(">>> PASS: Health endpoint verified.")
    except Exception as e:
        print(f">>> FAIL: Health endpoint error: {e}")
        passed_all = False

    # Test 3: GET /api/languages
    print("\n[TEST 3] GET /api/languages")
    try:
        with urllib.request.urlopen(f"{base_url}/api/languages", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            print(f"Status Code: {resp.status}")
            print(f"Response: {json.dumps(data, indent=2)}")
            expected = {
                "supported_languages": [
                    {"code": "en", "name": "English"},
                    {"code": "hi", "name": "Hindi"}
                ]
            }
            assert resp.status == 200, f"Expected 200, got {resp.status}"
            assert data == expected, f"Expected {expected}, got {data}"
            print(">>> PASS: Languages endpoint verified.")
    except Exception as e:
        print(f">>> FAIL: Languages endpoint error: {e}")
        passed_all = False

    # Test 4: GET /docs (Swagger)
    print("\n[TEST 4] GET /docs (Swagger Documentation)")
    try:
        with urllib.request.urlopen(f"{base_url}/docs", timeout=2) as resp:
            content = resp.read().decode()
            print(f"Status Code: {resp.status}")
            assert resp.status == 200, f"Expected status 200, got {resp.status}"
            assert "swagger-ui" in content.lower(), "Expected Swagger UI in HTML response"
            print(">>> PASS: Swagger docs (/docs) verified.")
    except Exception as e:
        print(f">>> FAIL: Swagger docs error: {e}")
        passed_all = False

    # Test 5: GET /openapi.json (OpenAPI Schema)
    print("\n[TEST 5] GET /openapi.json (OpenAPI Schema)")
    try:
        with urllib.request.urlopen(f"{base_url}/openapi.json", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            print(f"Status Code: {resp.status}")
            print(f"API Title: {data.get('info', {}).get('title')}")
            print(f"API Version: {data.get('info', {}).get('version')}")
            assert resp.status == 200, f"Expected 200, got {resp.status}"
            assert data.get("info", {}).get("title") == "MediTranslate"
            assert "/api/languages" in data.get("paths", {})
            print(">>> PASS: OpenAPI specification verified.")
    except Exception as e:
        print(f">>> FAIL: OpenAPI schema error: {e}")
        passed_all = False

    # Test 6: Verify app runs without PostgreSQL credentials
    print("\n[TEST 6] Database Graceful Fallback Verification")
    from app.database import engine, get_db
    print(f"Engine status without DB: {engine}")
    db_gen = get_db()
    db_session = next(db_gen)
    print(f"Session provided without DB: {db_session}")
    assert engine is None, "Expected engine to be None when DATABASE_URL is not set"
    assert db_session is None, "Expected None session when DB is unconfigured"
    print(">>> PASS: Database fallback verified without active DB.")

    if server_instance:
        server_instance.should_exit = True

    if not passed_all:
        print("\nSUMMARY: SOME TESTS FAILED")
        sys.exit(1)
    else:
        print("\nSUMMARY: ALL TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)


if __name__ == "__main__":
    test_endpoints()
