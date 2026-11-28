# MediTranslate – AI-Powered Medical Communication Assistant

MediTranslate is a web application designed to bridge language barriers between healthcare providers and patients. In medical consultations where doctors and patients speak different languages, clear and accurate communication is critical to diagnosis, treatment, and patient safety.

MediTranslate facilitates real-time multilingual communication, initially supporting:
- **English** (`en-IN`)
- **Hindi** (`hi-IN`)

---

## Current Status: Milestone 2 Complete

- **Milestone 1:** Backend Architecture, Project Setup, and Core FastAPI Endpoints.
- **Milestone 2:** Speech-to-Text (STT) Integration with Sarvam AI (`saaras:v4` in `transcribe` mode).
- *(Future Milestones: Machine Translation and Text-to-Speech).*

---

## Technology Stack

- **Language:** Python 3.12+
- **Framework:** FastAPI
- **ASGI Server:** Uvicorn
- **AI Speech-to-Text:** Sarvam AI Python SDK (`sarvamai`, model `saaras:v4`)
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
│   │   └── translation.py       # Translation & language metadata endpoints
│   │
│   ├── services/                # Service layer & business logic
│   │   ├── __init__.py
│   │   └── speech.py            # Sarvam AI STT client, audio validation, error handling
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

# Database Configuration (PostgreSQL - Optional for Milestones 1 & 2)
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

### 1. Speech-to-Text Endpoint
- **Method:** `POST`
- **Path:** `/api/speech-to-text`
- **Content-Type:** `multipart/form-data`
- **Form Parameters:**
  - `file`: (Binary audio file) Supported formats: `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.aac`, `.webm`, `.amr`, `.aiff`. Maximum duration: **30 seconds**.
  - `language_code`: (String) `en-IN` (English) or `hi-IN` (Hindi).
- **Successful Response (200 OK):**
  ```json
  {
    "success": true,
    "original_language": "hi-IN",
    "transcribed_text": "मेरे पेट में दर्द हो रहा है।",
    "request_id": "20261128_5ab3e63f-82d0-4a4a-a174-58ef6be69183"
  }
  ```
- **Error Responses:**
  - `400 Bad Request`: Empty file, unsupported format, unsupported language code, or audio exceeding 30 seconds.
  - `500 Internal Server Error`: Unconfigured Sarvam API key or unexpected server error.
  - `502 Bad Gateway`: External Sarvam AI communication or network error.

### 2. Supported Languages Endpoint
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

### 3. Root Endpoint
- **Method:** `GET`
- **Path:** `/`
- **Response:** `{"message": "Welcome to MediTranslate API", "status": "running"}`

### 4. Health Check Endpoint
- **Method:** `GET`
- **Path:** `/health`
- **Response:** `{"status": "healthy"}`

---

## Postman Testing Instructions

1. Open **Postman** and create a new request:
   - **Method:** `POST`
   - **URL:** `http://127.0.0.1:8000/api/speech-to-text`
2. Select the **Body** tab and choose **form-data**.
3. Add the following key-value pairs:
   - **Key 1:** `file`
     - Change the type dropdown from *Text* to *File*.
     - Click *Select Files* and upload your recording (e.g. `tests/audio/doctor_english.wav` or `tests/audio/patient_hindi.wav`).
   - **Key 2:** `language_code`
     - Value: `en-IN` (or `hi-IN`).
4. Click **Send**.
5. Inspect the JSON response containing `success`, `original_language`, `transcribed_text`, and `request_id`.

---

## Running Automated Tests

Run the complete test suite including regression, validation, and live Sarvam STT checks:

```bash
python tests/test_speech.py
```
