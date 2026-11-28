# MediTranslate – AI-Powered Medical Communication Assistant

MediTranslate is a web application designed to bridge language barriers between healthcare providers and patients. In medical consultations where doctors and patients speak different languages, clear and accurate communication is critical to diagnosis, treatment, and patient safety.

MediTranslate facilitates real-time multilingual communication, supporting:
- **English** (`en-IN`)
- **Hindi** (`hi-IN`)

---

## Current Status: Milestone 4 Complete

- **Milestone 1:** Backend Architecture, Project Setup, and Core FastAPI Endpoints.
- **Milestone 2:** Speech-to-Text (STT) Integration with Sarvam AI (`saaras:v4` in `transcribe` mode).
- **Milestone 3:** Text Translation Integration with Sarvam AI (`sarvam-translate:v1`).
- **Milestone 4:** Text-to-Speech (TTS) Integration with Sarvam AI (`bulbul:v4-flash`).

---

## Technology Stack

- **Language:** Python 3.12+
- **Framework:** FastAPI
- **ASGI Server:** Uvicorn
- **AI Speech-to-Text:** Sarvam AI Python SDK (`sarvamai`, model `saaras:v4`)
- **AI Text Translation:** Sarvam AI Python SDK (`sarvamai`, model `sarvam-translate:v1`)
- **AI Text-to-Speech:** Sarvam AI Python SDK (`sarvamai`, model `bulbul:v4-flash`)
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
│   │   ├── translation.py       # Translation endpoints (POST /api/translate/text, GET /api/languages)
│   │   └── tts.py               # Text-to-speech endpoint (POST /api/text-to-speech)
│   │
│   ├── services/                # Service layer & business logic
│   │   ├── __init__.py
│   │   ├── speech.py            # Sarvam AI STT client, audio validation, error handling
│   │   ├── translation.py       # Sarvam AI Translation client, validation, error handling
│   │   └── tts.py               # Sarvam AI TTS client, base64 decoding, speaker selection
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
├── tests/                       # Tiered test suite
│   ├── unit/                    # Tier 1: Fast, offline, 100% mocked unit tests
│   │   ├── test_general.py      # Milestone 1 regression tests
│   │   ├── test_speech.py       # Milestone 2 STT unit & validation tests
│   │   ├── test_translation.py # Milestone 3 Translation unit & validation tests
│   │   └── test_tts.py          # Milestone 4 TTS unit & validation tests
│   │
│   ├── live/                    # Tier 2: On-demand live integration tests
│   │   └── test_live_sarvam.py  # Live Sarvam AI API execution (STT, Translate, TTS)
│   │
│   ├── test_tts.py              # Standalone Milestone 4 TTS test suite
│   └── audio/                   # Generated test audio files (English, Hindi, edge cases)
│
├── run_tests.py                 # Unified test runner (`python run_tests.py [--live]`)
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

# Database Configuration (PostgreSQL - Optional for Milestones 1-4)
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

### 1. Text-to-Speech Endpoint (Milestone 4)
- **Method:** `POST`
- **Path:** `/api/text-to-speech`
- **Content-Type:** `application/json`
- **Supported Languages & Automatic Speaker Mapping:**
  - `hi-IN` (Hindi) $\rightarrow$ Speaker: `kavya_hi_conversational`
  - `en-IN` (English) $\rightarrow$ Speaker: `simran_en_customer`
- **Model:** `bulbul:v4-flash`
- **Output:** Binary MP3 audio (`audio/mpeg`) with `X-Request-ID` response header.
- **Validation Rules:**
  - Non-empty, non-whitespace text.
  - Maximum length: 2,500 characters.
  - Supported language codes: `en-IN` and `hi-IN`.

#### Request Example (Hindi):
```json
{
  "text": "आपको दर्द कहाँ हो रहा है?",
  "language_code": "hi-IN"
}
```

#### Request Example (English):
```json
{
  "text": "Where are you experiencing pain?",
  "language_code": "en-IN"
}
```

#### Successful Response (`200 OK`):
- **Content-Type:** `audio/mpeg`
- **Headers:** `X-Request-ID: 20261128_d6ac1a96-a96c-4b11-9631-3ce4ca8cc5c2`
- **Body:** Binary MP3 audio stream.

#### Error Responses:
- `400 Bad Request`: Validation failure (empty text, text > 2,500 chars, or unsupported language code).
- `500 Internal Server Error`: Missing/unconfigured Sarvam API key or unexpected server error.
- `502 Bad Gateway`: Sarvam AI service failure, empty audio payload, or network timeout.

#### Frontend Audio Integration Example (JavaScript / React):
```javascript
async function playSynthesizedSpeech(text, languageCode) {
  const response = await fetch("http://127.0.0.1:8000/api/text-to-speech", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, language_code: languageCode }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || "TTS synthesis failed");
  }

  // Convert binary response to an audio blob and play immediately
  const blob = await response.blob();
  const audioUrl = URL.createObjectURL(blob);
  const audio = new Audio(audioUrl);
  await audio.play();
}

// Example usage:
// playSynthesizedSpeech("Where are you experiencing pain?", "en-IN");
// playSynthesizedSpeech("आपको दर्द कहाँ हो रहा है?", "hi-IN");
```

---

### 2. Text Translation Endpoint (Milestone 3)
- **Method:** `POST`
- **Path:** `/api/translate/text`
- **Content-Type:** `application/json`
- **Supported Language Pairs:** `en-IN` $\leftrightarrow$ `hi-IN`
- **Request Example:**
  ```json
  {
    "text": "Where are you experiencing pain?",
    "source_language": "en-IN",
    "target_language": "hi-IN"
  }
  ```
- **Response (`200 OK`):**
  ```json
  {
    "success": true,
    "original_text": "Where are you experiencing pain?",
    "translated_text": "आपको दर्द कहाँ हो रहा है?",
    "source_language": "en-IN",
    "target_language": "hi-IN",
    "request_id": "20261128_4ff7c4e3-9c07-4126-9847-5930f8085feb"
  }
  ```

---

### 3. Speech-to-Text Endpoint (Milestone 2)
- **Method:** `POST`
- **Path:** `/api/speech-to-text`
- **Content-Type:** `multipart/form-data`
- **Form Parameters:**
  - `file`: (Binary audio file $\le$ 30 seconds)
  - `language_code`: `en-IN` or `hi-IN`
- **Response (`200 OK`):**
  ```json
  {
    "success": true,
    "original_language": "hi-IN",
    "transcribed_text": "मेरे पेट में दर्द हो रहा है।",
    "request_id": "20261128_b986ea74-cc0d-4b51-b73e-c9d2d06c420e"
  }
  ```

---

### 4. General Endpoints (Milestone 1)
- **GET `/api/languages`**: Returns supported languages metadata.
- **GET `/`**: Service status (`running`).
- **GET `/health`**: Liveness probe (`healthy`).

---

## How to Test Using Swagger UI

1. Start the server:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. Navigate to **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**.
3. Open **`POST /api/text-to-speech`** under the **Text-to-Speech** section.
4. Click **Try it out**.
5. Input the request body:
   ```json
   {
     "text": "Where are you experiencing pain?",
     "language_code": "en-IN"
   }
   ```
6. Click **Execute**.
7. Swagger UI renders an inline audio player directly in your browser allowing you to listen to the generated speech!

---

## Running Automated Tests

MediTranslate employs a tiered test architecture:

### Tier 1: Fast Mocked Unit Tests (Zero API Calls, Free, Runs in <0.5s)
```bash
python run_tests.py
```
Or run the dedicated Milestone 4 test suite:
```bash
python tests/test_tts.py
```

### Tier 2: Live Integration Tests (Requires Active `SARVAM_API_KEY`)
```bash
python run_tests.py --live
```
