# MediTranslate – AI-Powered Medical Communication Assistant

MediTranslate is a web application designed to bridge language barriers between healthcare providers and patients. In medical consultations where doctors and patients speak different languages, clear and accurate communication is critical to diagnosis, treatment, and patient safety.

MediTranslate facilitates real-time multilingual communication, initially supporting:
- **English** (`en-IN`)
- **Hindi** (`hi-IN`)

---

## Current Status: Milestone 3 Complete

- **Milestone 1:** Backend Architecture, Project Setup, and Core FastAPI Endpoints.
- **Milestone 2:** Speech-to-Text (STT) Integration with Sarvam AI (`saaras:v4` in `transcribe` mode).
- **Milestone 3:** Text Translation Integration with Sarvam AI (`sarvam-translate:v1`).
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
├── tests/                       # Automated test suite
│   ├── test_speech.py           # Unit, validation, and live STT verification tests
│   ├── test_translation.py      # Unit, validation, mock, and live Translation tests
│   └── audio/                   # Generated test audio files (English, Hindi, edge cases)
│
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

#### Request Example (Hindi to English):
```json
{
  "text": "मेरे पेट में दर्द हो रहा है।",
  "source_language": "hi-IN",
  "target_language": "en-IN"
}
```

#### Response Example (200 OK):
```json
{
  "success": true,
  "original_text": "मेरे पेट में दर्द हो रहा है।",
  "translated_text": "My stomach hurts.",
  "source_language": "hi-IN",
  "target_language": "en-IN",
  "request_id": "20261128_9fad6cbd-64df-47de-921b-57171b44147f"
}
```

#### Error Responses:
- `400 Bad Request`: Validation failure (empty text, text > 2,000 characters, unsupported language, or identical source and target languages).
- `500 Internal Server Error`: Missing/unconfigured Sarvam API key or unexpected server error.
- `502 Bad Gateway`: Sarvam AI service failure or network connectivity error.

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

### 3. Supported Languages Endpoint (Milestone 1)
- **Method:** `GET`
- **Path:** `/api/languages`
- **Response (200 OK):**
  ```json
  {
    "supported_languages": [
      {"code": "en", "name": "English"},
      {"code": "hi", "name": "Hindi"}
    ]
  }
  ```

---

### 4. Root & Health Check Endpoints (Milestone 1)
- **GET `/`**: Returns service status `{"message": "Welcome to MediTranslate API", "status": "running"}`.
- **GET `/health`**: Returns liveness status `{"status": "healthy"}`.

---

## How to Test Using Swagger UI

1. Start the server:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. Open your browser and navigate to:
   **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**
3. Locate the **Translation** tag and click on `POST /api/translate/text`.
4. Click **Try it out**.
5. Paste the test payload in the **Request body** editor:
   ```json
   {
     "text": "Where are you experiencing pain?",
     "source_language": "en-IN",
     "target_language": "hi-IN"
   }
   ```
6. Click **Execute**.
7. Scroll down to review the `200 OK` response with `translated_text: "आपको दर्द कहाँ हो रहा है?"`.

---

## Running Automated Tests

Run the complete test suite:

### 1. Translation Tests (Milestone 3)
```bash
python tests/test_translation.py
```

### 2. Speech-to-Text Tests (Milestone 2)
```bash
python tests/test_speech.py
```
