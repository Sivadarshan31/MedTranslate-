# MediTranslate – AI-Powered Medical Communication Assistant

MediTranslate is a web application designed to bridge language barriers between healthcare providers and patients. In medical consultations where doctors and patients speak different languages, clear and accurate communication is critical to diagnosis, treatment, and patient safety.

MediTranslate facilitates real-time multilingual communication, initially supporting:
- **English** (`en`)
- **Hindi** (`hi`)

Future milestones will incorporate **Sarvam AI** services for Indian language Speech-to-Text (STT), Machine Translation, and Text-to-Speech (TTS).

---

## Technology Stack

- **Language:** Python 3.12+
- **Framework:** FastAPI
- **ASGI Server:** Uvicorn
- **Database ORM:** SQLAlchemy 2.0+
- **Database Driver:** Psycopg 3 (`psycopg[binary]`)
- **Data Validation & Settings:** Pydantic v2 & Pydantic-Settings
- **Environment Management:** python-dotenv
- **Version Control:** Git & GitHub

---

## Backend Folder Structure

```text
meditranslate/
│
├── app/
│   ├── main.py              # FastAPI application initialization & middleware
│   │
│   ├── routes/              # API route definitions
│   │   ├── __init__.py
│   │   └── translation.py   # Translation & language endpoints
│   │
│   ├── services/            # Service layer & business logic
│   │   └── __init__.py
│   │
│   ├── core/                # Core configurations & settings
│   │   ├── __init__.py
│   │   └── config.py        # Pydantic Settings management
│   │
│   ├── schemas/             # Pydantic request and response schemas
│   │   └── __init__.py
│   │
│   ├── models/              # SQLAlchemy database ORM models
│   │   └── __init__.py
│   │
│   └── database/            # Database engine and session configuration
│       └── __init__.py
│
├── .env                     # Local environment variables (git-ignored)
├── .env.example             # Template for required environment variables
├── .gitignore               # Git ignore patterns
├── requirements.txt         # Project Python dependencies
└── README.md                # Project documentation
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

*(If execution policy blocks script execution on Windows, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` or activate via CMD `venv\Scripts\activate.bat`)*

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

Copy `.env.example` to create a local `.env` file:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

### Available Configuration Variables

| Variable | Description | Default / Example Value |
| :--- | :--- | :--- |
| `APP_NAME` | Name of the application | `MediTranslate` |
| `APP_VERSION` | Application semantic version | `1.0.0` |
| `DEBUG` | Enable/disable debug mode | `True` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+psycopg://postgres:postgres@localhost:5432/meditranslate_db` |
| `SARVAM_API_KEY` | Placeholder for future Sarvam AI API integration | `your_sarvam_api_key_here` |
| `CORS_ORIGINS` | Permitted frontend origins (comma-separated or list) | `http://localhost:3000,http://localhost:5173` |

> **Note:** For Milestone 1, database credentials are optional. If `DATABASE_URL` is empty, the application starts gracefully without requiring an active PostgreSQL instance.

---

## How to Start the FastAPI Server

Run Uvicorn from the project root:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- `--reload`: Enables hot reloading on code changes during development.
- `--host 127.0.0.1`: Binds the server to localhost.
- `--port 8000`: Specifies port 8000.

---

## How to Access Swagger Documentation

Once the server is running, open your web browser and navigate to:

- **Interactive Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Alternative UI:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **OpenAPI JSON Specification:** [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

---

## Available Initial API Endpoints

### 1. Root Endpoint
- **Method:** `GET`
- **Path:** `/`
- **Description:** Verifies that the API service is up and running.
- **Response:**
  ```json
  {
    "message": "Welcome to MediTranslate API",
    "status": "running"
  }
  ```

### 2. Health Check Endpoint
- **Method:** `GET`
- **Path:** `/health`
- **Description:** Basic liveness/readiness probe.
- **Response:**
  ```json
  {
    "status": "healthy"
  }
  ```

### 3. Supported Languages Endpoint
- **Method:** `GET`
- **Path:** `/api/languages`
- **Description:** Returns the list of supported medical translation languages.
- **Response:**
  ```json
  {
    "supported_languages": [
      {
        "code": "en",
        "name": "English"
      },
      {
        "code": "hi",
        "name": "Hindi"
      }
    ]
  }
  ```
