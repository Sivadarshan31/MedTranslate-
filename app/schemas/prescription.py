from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class MedicationItem(BaseModel):
    """Structured representation of a prescribed medication."""
    model_config = ConfigDict(extra="ignore")

    name: str = Field(..., description="Medication brand or generic name", examples=["Paracetamol"])
    dosage: str = Field("Needs clarification", description="Dosage (e.g., 650mg, 10ml)", examples=["650mg"])
    frequency: str = Field("Needs clarification", description="Dosing frequency", examples=["Twice daily"])
    duration: str = Field("Needs clarification", description="Duration of medication course", examples=["3 days"])
    instructions: str = Field("None specified", description="Special instructions or timing", examples=["Take after meals"])


class PrescriptionGenerateRequest(BaseModel):
    """Payload to generate an AI prescription draft from doctor consultation notes."""
    session_id: Optional[int] = Field(
        None,
        description="Optional consultation session ID to associate this prescription with",
        examples=[1],
    )
    doctor_notes: str = Field(
        ...,
        description="Original consultation statements and instructions from the attending physician",
        examples=["Patient has fever. Prescribed Paracetamol 650mg twice daily for 3 days. Drink plenty of water."],
    )


class PrescriptionApproveRequest(BaseModel):
    """Payload for physician to review, edit, and approve a prescription."""
    diagnosis: Optional[str] = Field(None, description="Doctor-confirmed diagnosis", examples=["Acute viral fever"])
    medications: Optional[list[MedicationItem]] = Field(None, description="Doctor-confirmed list of medications")
    advice_and_instructions: Optional[list[str]] = Field(None, description="Doctor-confirmed non-pharmacological advice")
    doctor_notes: Optional[str] = Field(None, description="Optional updated doctor's consultation notes")


class PrescriptionRejectRequest(BaseModel):
    """Payload to reject an AI-generated prescription draft."""
    rejection_reason: Optional[str] = Field(
        "Rejected by physician upon review",
        description="Reason for rejecting the prescription draft",
        examples=["Dosage was not appropriate for patient weight"],
    )


class PrescriptionResponse(BaseModel):
    """Structured prescription response representation."""
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(None, description="Prescription record ID in database", examples=[1])
    session_id: Optional[int] = Field(None, description="Associated consultation session ID", examples=[1])
    doctor_notes: str = Field(..., description="Original consultation statements")
    diagnosis: str = Field(..., description="Extracted or confirmed diagnosis")
    symptoms: list[str] = Field(default_factory=list, description="Explicitly stated patient symptoms")
    medications: list[MedicationItem] = Field(default_factory=list, description="Structured medications")
    advice_and_instructions: list[str] = Field(default_factory=list, description="Clinical advice and instructions")
    clarifications_needed: list[str] = Field(default_factory=list, description="Items requiring physician clarification")
    approval_status: str = Field("PENDING_REVIEW", description="Status: PENDING_REVIEW, APPROVED, or REJECTED", examples=["PENDING_REVIEW"])
    created_at: Optional[datetime] = Field(None, description="Draft creation timestamp")
    approved_at: Optional[datetime] = Field(None, description="Physician approval timestamp")
    disclaimer: str = Field(
        "This is an AI-generated draft derived solely from doctor statements. It must be reviewed and approved by a qualified physician before clinical use.",
        description="Medical safety disclaimer",
    )


class PrescriptionListResponse(BaseModel):
    """Response containing multiple prescriptions."""
    session_id: Optional[int] = Field(None, description="Consultation session ID")
    count: int = Field(..., description="Total count of prescriptions returned")
    prescriptions: list[PrescriptionResponse] = Field(..., description="List of prescriptions")
