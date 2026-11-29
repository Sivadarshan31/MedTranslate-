import json
import os
import sys
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import ConsultationSession, Prescription
from app.services.prescription import (
    PrescriptionConnectionError,
    PrescriptionGenerationError,
    PrescriptionModelNotFoundError,
    PrescriptionTimeoutError,
    PrescriptionValidationError,
    generate_prescription_draft,
    normalize_prescription_data,
    validate_doctor_notes,
)


def get_test_db_session():
    """Create an isolated, in-memory SQLite database session for unit testing."""
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db = TestingSessionLocal()
    return db, TestingSessionLocal


async def run_prescription_unit_tests():
    """
    100% mocked unit tests for AI Prescription Generation:
    Makes ZERO external network calls to Ollama.
    """
    print("\n[UNIT TEST] AI Prescription Generation Validations & Mocked Operations")

    db, TestingSessionLocal = get_test_db_session()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # Create a test consultation session in the DB
        session_record = ConsultationSession(
            title="General Consultation",
            doctor_language="en-IN",
            patient_language="hi-IN",
        )
        db.add(session_record)
        db.commit()
        db.refresh(session_record)
        session_id = session_record.id

        # -------------------------------------------------------------
        # 1. Prescription generation with valid doctor notes
        # -------------------------------------------------------------
        mock_draft_valid = {
            "doctor_notes": "Patient has acute pharyngitis. Prescribed Amoxicillin 500mg three times daily for 5 days. Warm salt gargles.",
            "diagnosis": "Acute Pharyngitis",
            "symptoms": ["Sore throat", "Fever"],
            "medications": [
                {
                    "name": "Amoxicillin",
                    "dosage": "500mg",
                    "frequency": "Three times daily",
                    "duration": "5 days",
                    "instructions": "Take after meals",
                }
            ],
            "advice_and_instructions": ["Gargle with warm salt water", "Hydrate well"],
            "clarifications_needed": [],
            "approval_status": "PENDING_REVIEW",
        }
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=mock_draft_valid)):
            res = await client.post(
                "/api/prescription/generate",
                json={
                    "session_id": session_id,
                    "doctor_notes": mock_draft_valid["doctor_notes"],
                },
            )
            assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
            data = res.json()
            assert data["diagnosis"] == "Acute Pharyngitis"
            assert data["approval_status"] == "PENDING_REVIEW"
            assert data["approved_at"] is None
            assert len(data["medications"]) == 1
            assert data["medications"][0]["name"] == "Amoxicillin"
            assert data["medications"][0]["dosage"] == "500mg"
            created_prescription_id = data["id"]
            print("  [PASS] 1. Prescription generation with valid doctor notes -> 200 OK (PENDING_REVIEW)")

        # -------------------------------------------------------------
        # 2. Missing medication dosage -> Needs clarification
        # -------------------------------------------------------------
        raw_missing_dosage = {
            "diagnosis": "Hypertension",
            "symptoms": [],
            "medications": [
                {
                    "name": "Amlodipine",
                    "dosage": "",
                    "frequency": "Once daily",
                    "duration": "30 days",
                    "instructions": "In morning",
                }
            ],
            "advice_and_instructions": [],
            "clarifications_needed": [],
        }
        normalized_2 = normalize_prescription_data(raw_missing_dosage, "Amlodipine once daily for 30 days")
        assert normalized_2["medications"][0]["dosage"] == "Needs clarification"
        assert any("dosage" in c.lower() for c in normalized_2["clarifications_needed"])

        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=normalized_2)):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Amlodipine once daily for 30 days."},
            )
            assert res.status_code == 200
            data = res.json()
            assert data["medications"][0]["dosage"] == "Needs clarification"
            assert any("dosage" in c.lower() for c in data["clarifications_needed"])
            print("  [PASS] 2. Missing medication dosage -> normalized to 'Needs clarification'")

        # -------------------------------------------------------------
        # 3. Missing medication frequency -> Needs clarification
        # -------------------------------------------------------------
        raw_missing_freq = {
            "diagnosis": "Pain",
            "symptoms": ["Back pain"],
            "medications": [
                {
                    "name": "Ibuprofen",
                    "dosage": "400mg",
                    "frequency": "None",
                    "duration": "3 days",
                    "instructions": "With water",
                }
            ],
            "advice_and_instructions": [],
            "clarifications_needed": [],
        }
        normalized_3 = normalize_prescription_data(raw_missing_freq, "Ibuprofen 400mg for 3 days")
        assert normalized_3["medications"][0]["frequency"] == "Needs clarification"
        assert any("frequency" in c.lower() for c in normalized_3["clarifications_needed"])

        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=normalized_3)):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Ibuprofen 400mg for 3 days."},
            )
            assert res.status_code == 200
            data = res.json()
            assert data["medications"][0]["frequency"] == "Needs clarification"
            assert any("frequency" in c.lower() for c in data["clarifications_needed"])
            print("  [PASS] 3. Missing medication frequency -> normalized to 'Needs clarification'")

        # -------------------------------------------------------------
        # 4. Missing medication duration -> Needs clarification
        # -------------------------------------------------------------
        raw_missing_dur = {
            "diagnosis": "Acid reflux",
            "symptoms": ["Heartburn"],
            "medications": [
                {
                    "name": "Omeprazole",
                    "dosage": "20mg",
                    "frequency": "Once daily before breakfast",
                    "duration": "",
                    "instructions": "Empty stomach",
                }
            ],
            "advice_and_instructions": [],
            "clarifications_needed": [],
        }
        normalized_4 = normalize_prescription_data(raw_missing_dur, "Omeprazole 20mg once daily before breakfast")
        assert normalized_4["medications"][0]["duration"] == "Needs clarification"
        assert any("duration" in c.lower() for c in normalized_4["clarifications_needed"])

        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=normalized_4)):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Omeprazole 20mg once daily before breakfast."},
            )
            assert res.status_code == 200
            data = res.json()
            assert data["medications"][0]["duration"] == "Needs clarification"
            assert any("duration" in c.lower() for c in data["clarifications_needed"])
            print("  [PASS] 4. Missing medication duration -> normalized to 'Needs clarification'")

        # -------------------------------------------------------------
        # 5. Hindi / Unicode input validation
        # -------------------------------------------------------------
        hindi_notes = "मरीज़ को बुखार है। पेरासिटामोल 650mg दिन में दो बार 3 दिन के लिए लें।"
        validate_doctor_notes(hindi_notes)

        mock_hindi_draft = {
            "doctor_notes": hindi_notes,
            "diagnosis": "वायरल बुखार (Viral Fever)",
            "symptoms": ["बुखार (Fever)"],
            "medications": [
                {
                    "name": "Paracetamol",
                    "dosage": "650mg",
                    "frequency": "दिन में दो बार",
                    "duration": "3 दिन",
                    "instructions": "भोजन के बाद",
                }
            ],
            "advice_and_instructions": ["आराम करें"],
            "clarifications_needed": [],
            "approval_status": "PENDING_REVIEW",
        }
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=mock_hindi_draft)):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": hindi_notes},
            )
            assert res.status_code == 200
            data = res.json()
            assert "बुखार" in data["diagnosis"]
            assert data["approval_status"] == "PENDING_REVIEW"
            print("  [PASS] 5. Hindi / Unicode input validation -> 200 OK")

        # -------------------------------------------------------------
        # 6. Empty input validation
        # -------------------------------------------------------------
        res_empty = await client.post(
            "/api/prescription/generate",
            json={"session_id": session_id, "doctor_notes": "   "},
        )
        assert res_empty.status_code == 400
        assert "empty" in res_empty.json().get("detail", "").lower()
        print("  [PASS] 6. Empty doctor notes validation -> 400 Bad Request")

        # -------------------------------------------------------------
        # 7. Ollama service unavailable (503)
        # -------------------------------------------------------------
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(side_effect=PrescriptionConnectionError("Ollama service is unreachable at http://localhost:11434"))):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Prescribed Paracetamol 500mg."},
            )
            assert res.status_code == 503
            assert "unreachable" in res.json().get("detail", "").lower()
            print("  [PASS] 7. Ollama service unavailable -> 503 Service Unavailable")

        # -------------------------------------------------------------
        # 8. Ollama timeout (504)
        # -------------------------------------------------------------
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(side_effect=PrescriptionTimeoutError("Prescription generation timed out after 30 seconds"))):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Prescribed Paracetamol 500mg."},
            )
            assert res.status_code == 504
            assert "timed out" in res.json().get("detail", "").lower()
            print("  [PASS] 8. Ollama request timeout -> 504 Gateway Timeout")

        # -------------------------------------------------------------
        # 9. Malformed JSON response from model (502)
        # -------------------------------------------------------------
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(side_effect=PrescriptionGenerationError("Model generated invalid JSON output."))):
            res = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Prescribed Paracetamol 500mg."},
            )
            assert res.status_code == 502
            assert "invalid json" in res.json().get("detail", "").lower()
            print("  [PASS] 9. Malformed JSON response -> 502 Bad Gateway")

        # -------------------------------------------------------------
        # 10. Doctor approval
        # -------------------------------------------------------------
        res_approve = await client.post(
            f"/api/prescription/{created_prescription_id}/approve",
            json={
                "diagnosis": "Confirmed Acute Pharyngitis",
                "medications": [
                    {
                        "name": "Amoxicillin",
                        "dosage": "500mg",
                        "frequency": "Three times daily",
                        "duration": "5 days",
                        "instructions": "Take after meals",
                    }
                ],
                "advice_and_instructions": ["Gargle with warm salt water"],
            },
        )
        assert res_approve.status_code == 200
        approve_data = res_approve.json()
        assert approve_data["approval_status"] == "APPROVED"
        assert approve_data["approved_at"] is not None
        assert approve_data["diagnosis"] == "Confirmed Acute Pharyngitis"
        print("  [PASS] 10. Doctor approval workflow -> 200 OK (Status updated to APPROVED)")

        # -------------------------------------------------------------
        # 11. Rejected prescription
        # -------------------------------------------------------------
        with patch("app.routes.prescription.generate_prescription_draft", AsyncMock(return_value=mock_draft_valid)):
            res_new_draft = await client.post(
                "/api/prescription/generate",
                json={"session_id": session_id, "doctor_notes": "Prescribed Amoxicillin."},
            )
            new_draft_id = res_new_draft.json()["id"]

        res_reject = await client.post(
            f"/api/prescription/{new_draft_id}/reject",
            json={"rejection_reason": "Patient is allergic to penicillin"},
        )
        assert res_reject.status_code == 200
        assert res_reject.json()["approval_status"] == "REJECTED"
        print("  [PASS] 11. Rejected prescription workflow -> 200 OK (Status updated to REJECTED)")

        # -------------------------------------------------------------
        # 12. Retrieving prescriptions by ID and session ID
        # -------------------------------------------------------------
        # By ID
        res_get_id = await client.get(f"/api/prescription/{created_prescription_id}")
        assert res_get_id.status_code == 200
        assert res_get_id.json()["id"] == created_prescription_id

        # By Session ID (default: only APPROVED prescriptions exposed)
        res_get_session = await client.get(f"/api/prescription/session/{session_id}")
        assert res_get_session.status_code == 200
        session_prescriptions = res_get_session.json()["prescriptions"]
        assert all(p["approval_status"] == "APPROVED" for p in session_prescriptions)

        # By Session ID with include_pending=True
        res_get_session_all = await client.get(f"/api/prescription/session/{session_id}?include_pending=true")
        assert res_get_session_all.status_code == 200
        assert res_get_session_all.json()["count"] >= 2
        print("  [PASS] 12. Retrieving prescriptions by ID & Session ID (filtering unapproved drafts)")

        # -------------------------------------------------------------
        # 13. Database persistence verification
        # -------------------------------------------------------------
        saved_db_record = db.query(Prescription).filter(Prescription.id == created_prescription_id).first()
        assert saved_db_record is not None
        assert saved_db_record.approval_status == "APPROVED"
        assert saved_db_record.diagnosis == "Confirmed Acute Pharyngitis"
        print("  [PASS] 13. Database persistence verified in SQLAlchemy ORM")

    app.dependency_overrides.clear()
    print("ALL 13 PRESCRIPTION UNIT TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_prescription_unit_tests())
