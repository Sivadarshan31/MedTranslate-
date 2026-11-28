# MediTranslate – AI-Powered Medical Communication Assistant

MediTranslate is a web application designed to bridge language barriers between healthcare providers and patients. In medical consultations where doctors and patients speak different languages, clear and accurate communication is critical to diagnosis, treatment, and patient safety.

MediTranslate facilitates real-time multilingual communication, initially supporting:
- **English** (`en-IN`)
- **Hindi** (`hi-IN`)

---

## Current Status: Milestone 3 Complete (with Restructured Test Architecture)

- **Milestone 1:** Backend Architecture, Project Setup, and Core FastAPI Endpoints.
- **Milestone 2:** Speech-to-Text (STT) Integration with Sarvam AI (`saaras:v4` in `transcribe` mode).
- **Milestone 3:** Text Translation Integration with Sarvam AI (`sarvam-translate:v1`).
- **Test Suite Restructuring:** Separated fast, mocked unit tests (zero API calls) from live Sarvam integration tests.
- *(Future Milestones: Text-to-Speech).*

---

## Technology Stack

- **Language:** Python 3.12+
- **Framework:** FastAPI
- **ASGI Server:** Uvicorn
- **AI Speech-to-Text:** Sarvam AI Python SDK (`sarvamai`, model `saaras:v4`)
- **AI Text Translation:** Sarvam AI Python SDK (`sarvamai`, model `sarvam-translate:v1`)
- **Audio Validation:** Mutagen & Python Standard Library `wave`
- **Database ORM:** SQLAlchemy 2.0+ (prepared for subsequent milestones)
- **Database Driver:** Psycopg 3 (`psycopg[binary]`)
- **Data Validation & Settings:** Pydantic v2 & Pydantic-Settings
- **Environment Management:** python-dotenv
- **Version Control:** Git & GitHub

---

## Backend Folder Structure

```text
MedTranslate/
│
├── app/
│   ├── main.py                  # FastAPI application initialization & middleware
│   │
│   ├── routes/                  # API route definitions
│   │   ├── __init__.py
│   │   ├── speech.py            # Speech-to-text endpoint (POST /api/speech-to-text)
│   │   └── translation.py       # Translation endpoints (POST /api/translate/text, GET /api/languages)
│   │
│   ├── services/                # Service layer & business logic
│   │   ├── __init__.py
│   │   ├── speech.py            # Sarvam AI STT client, audio validation, error handling
│   │   └── translation.py       # Sarvam AI Translation client, validation, error handling
│   │
│   ├── core/                    # Core configurations & settings
│   │   ├── __init__.py
│   │   └── config.py            # Pydantic Settings management (.env)
│   │
│   ├── schemas/                 # Pydantic request and response schemas
│   │   └── __init__.py
│   │
│   ├── models/                  # SQLAlchemy database ORM models
│   │   └── __init__.py
│   │
│   └── database/                # Database engine and session configuration
│       └── __init__.py
│
├── tests/                       # Separated Two-Tier Test Suite
│   ├── unit/                    # Tier 1: Fast, offline, 100% mocked unit tests
│   │   ├── test_general.py      # General endpoints (/, /health, /api/languages, /openapi.json)
│   │   ├── test_speech.py       # STT validation & error handling (mocked Sarvam)
│   │   └── test_translation.py # Translation validation & error handling (mocked Sarvam)
│   │
│   ├── live/                    # Tier 2: Real live integration tests
│   │   └── test_live_sarvam.py  # End-to-end integration with live Sarvam AI servers
│   │
│   └── audio/                   # Test audio fixtures
│       ├── doctor_english.wav   # Spoken English question
│       ├── patient_hindi.wav    # Spoken Hindi patient complaint
│       ├── long_audio.wav       # 35s audio for duration limit testing
│       ├── empty_audio.wav      # 0-byte file for empty validation
│       └── invalid_file.txt     # Non-audio file for format validation
│
├── run_tests.py                 # Central automated test runner
├── .env                         # Local environment variables (git-ignored)
├── .env.example                 # Template for required environment variables
├── .gitignore                   # Git ignore patterns
├── requirements.txt             # Project Python dependencies
└── README.md                    # Project documentation
```

---

## Python Environment Setup

### 1. Prerequisites
Ensure Python 3.10+ (Python 3.12 recommended) is installed on your system.

### 2. Create a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
```

**macOS / Linux:**
```bash
python3 -m venv venv
```

### 3. Activate the Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
source venv/bin/activate
```

---

## Dependency Installation

With the virtual environment active, install the required packages:

```bash
pip install -r requirements.txt
```

---

## Environment Variable Configuration

Create a `.env` file in the project root:

```env
# Application Settings
APP_NAME=MediTranslate
APP_VERSION=1.0.0
DEBUG=True

# Database Configuration (PostgreSQL - Optional for Milestones 1-3)
DATABASE_URL=

# Sarvam AI API Configuration
SARVAM_API_KEY=your_actual_sarvam_api_key_here

# CORS Origins
CORS_ORIGINS=http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173
```

> **Security Note:** Never commit `.env` or expose your `SARVAM_API_KEY`. The backend masks credentials and will never echo keys in logs or API responses.

---

## How to Start the FastAPI Server

Run Uvicorn from the project root:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Interactive Swagger Documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Documentation:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## Available API Endpoints

### 1. Text Translation Endpoint (Milestone 3)
- **Method:** `POST`
- **Path:** `/api/translate/text`
- **Content-Type:** `application/json`
- **Supported Language Pairs:**
  - `en-IN` $\rightarrow$ `hi-IN` (English to Hindi)
  - `hi-IN` $\rightarrow$ `en-IN` (Hindi to English)
- **Validation Rules:**
  - Non-empty, non-whitespace text.
  - Maximum length: 2,000 characters.
  - `source_language` and `target_language` must be `en-IN` or `hi-IN`.
  - `source_language` and `target_language` cannot be identical.

#### Request Example (English to Hindi):
```json
{
  "text": "Where are you experiencing pain?",
  "source_language": "en-IN",
  "target_language": "hi-IN"
}
```

#### Response Example (200 OK):
```json
{
  "success": true,
  "original_text": "Where are you experiencing pain?",
  "translated_text": "आपको दर्द कहाँ हो रहा है?",
  "source_language": "en-IN",
  "target_language": "hi-IN",
  "request_id": "20261128_d60e2cd4-f5c6-4695-bf6e-f0a9ab5994c5"
}
```

---

### 2. Speech-to-Text Endpoint (Milestone 2)
- **Method:** `POST`
- **Path:** `/api/speech-to-text`
- **Content-Type:** `multipart/form-data`
- **Form Parameters:**
  - `file`: (Binary audio file) Supported formats: `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.aac`, `.webm`, `.amr`, `.aiff`. Maximum duration: **30 seconds**.
  - `language_code`: (String) `en-IN` or `hi-IN`.
- **Successful Response (200 OK):**
  ```json
  {
    "success": true,
    "original_language": "hi-IN",
    "transcribed_text": "मेरे पेट में दर्द हो रहा है।",
    "request_id": "20261128_5ab3e63f-82d0-4a4a-a174-58ef6be69183"
  }
  ```

---

### 3. Supported Languages & Health Check Endpoints (Milestone 1)
- **GET `/api/languages`**: Returns supported languages `{"supported_languages": [{"code": "en", "name": "English"}, {"code": "hi", "name": "Hindi"}]}`.
- **GET `/`**: Returns service status `{"message": "Welcome to MediTranslate API", "status": "running"}`.
- **GET `/health`**: Returns liveness status `{"status": "healthy"}`.

---

## Test Suite Architecture & Execution

The test suite is structured into two clearly separated tiers to prevent accidental API credit consumption:

```
tests/
├── unit/   <-- 100% Mocked, zero API calls, offline-capable, runs in ~0.2s
└── live/   <-- Real Sarvam AI calls, explicit opt-in only via --live
```

### 1. Running Unit Tests (Default — Safe & Fast)

Unit tests use mocks for all external Sarvam AI calls. They run completely offline, execute in milliseconds, and **never consume your Sarvam AI credits or rate limits**.

```bash
python run_tests.py
```

Covered in Unit Tests:
- General endpoints (`/`, `/health`, `/api/languages`, `/openapi.json`) and database fallback.
- Speech-to-Text: Empty audio, audio $>30$s, unsupported languages, invalid file types, missing API key, Sarvam API errors (502), and network timeouts (502).
- Text Translation: Empty text, text $>2,000$ characters, unsupported languages, identical source/target languages, missing API key, Sarvam API errors (502), and network timeouts (502).
- Mocked successful transcriptions and translations.

### 2. Running Live Integration Tests (Opt-in)

Live integration tests connect to the actual Sarvam AI platform (`saaras:v4` and `sarvam-translate:v1`) using the `SARVAM_API_KEY` configured in `.env`.

```bash
python run_tests.py --live
```

What `--live` executes:
1. Runs the entire unit test suite first to ensure system stability.
2. If unit tests pass, executes live end-to-end calls:
   - English Doctor audio $\rightarrow$ English transcription
   - Hindi Patient audio $\rightarrow$ Hindi transcription
   - English medical text $\rightarrow$ Hindi translation
   - Hindi medical text $\rightarrow$ English translation
3. If `SARVAM_API_KEY` is not configured, it informs you and safely skips without failing the build.

You can also run live integration tests standalone:
```bash
python tests/live/test_live_sarvam.py
```
