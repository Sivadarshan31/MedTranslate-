import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.routes.history import validate_session_exists
from app.schemas import ErrorResponse
from app.schemas.prescription import (
    PrescriptionApproveRequest,
    PrescriptionGenerateRequest,
    PrescriptionListResponse,
    PrescriptionRejectRequest,
    PrescriptionResponse,
)
from app.services.prescription import (
    PrescriptionAPIError,
    PrescriptionConnectionError,
    PrescriptionGenerationError,
    PrescriptionModelNotFoundError,
    PrescriptionNotFoundError,
    PrescriptionTimeoutError,
    PrescriptionValidationError,
    approve_prescription_record,
    create_prescription_record,
    format_prescription_response,
    generate_prescription_draft,
    get_prescription_by_id,
    get_prescriptions_by_session,
    reject_prescription_record,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/prescription", tags=["Prescription Generation"])


@router.post(
    "/generate",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI prescription draft",
    description=(
        "Processes the doctor's consultation notes with Qwen 2.5 (1.5B) via Ollama. "
        "Extracts explicitly stated medical information into a structured prescription draft. "
        "Returns the draft with 'PENDING_REVIEW' status. Does NOT save as an approved prescription."
    ),
    responses={
        200: {"model": PrescriptionResponse, "description": "Successfully generated prescription draft"},
        400: {"model": ErrorResponse, "description": "Validation error (empty notes, text too long)"},
        404: {"model": ErrorResponse, "description": "Consultation session ID not found"},
        502: {"model": ErrorResponse, "description": "Ollama model not installed or malformed model output"},
        503: {"model": ErrorResponse, "description": "Ollama service unavailable or unreachable"},
        504: {"model": ErrorResponse, "description": "Ollama request timeout (>30s)"},
    },
)
async def generate_prescription_endpoint(
    payload: PrescriptionGenerateRequest,
    db: Session | None = Depends(get_db),
) -> PrescriptionResponse:
    """
    Validates doctor notes, generates a structured prescription draft via Ollama,
    and returns a PENDING_REVIEW draft for physician verification.
    """
    validate_session_exists(db, payload.session_id)

    try:
        draft_dict = await generate_prescription_draft(payload.doctor_notes)

        # Persist draft to database if database connection is available
        if db is not None:
            record = create_prescription_record(db, payload.session_id, draft_dict)
            return format_prescription_response(record)
        else:
            # Fallback when database is unconfigured (prototype/offline mode)
            from app.schemas.prescription import MedicationItem
            med_items = [MedicationItem(**m) for m in draft_dict["medications"]]
            return PrescriptionResponse(
                id=None,
                session_id=payload.session_id,
                doctor_notes=draft_dict["doctor_notes"],
                diagnosis=draft_dict["diagnosis"],
                symptoms=draft_dict.get("symptoms", []),
                medications=med_items,
                advice_and_instructions=draft_dict.get("advice_and_instructions", []),
                clarifications_needed=draft_dict.get("clarifications_needed", []),
                approval_status="PENDING_REVIEW",
            )

    except PrescriptionValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PrescriptionConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except PrescriptionTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except (PrescriptionModelNotFoundError, PrescriptionGenerationError, PrescriptionAPIError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post(
    "/{prescription_id}/approve",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Doctor approval of prescription",
    description=(
        "Allows the attending physician to review, correct, and approve a prescription draft. "
        "Updates approval_status to 'APPROVED' and records the approved_at timestamp. "
        "AI output cannot approve itself; approval requires explicit physician invocation."
    ),
    responses={
        200: {"model": PrescriptionResponse, "description": "Prescription successfully approved"},
        400: {"model": ErrorResponse, "description": "Prescription is already approved or invalid"},
        404: {"model": ErrorResponse, "description": "Prescription ID not found"},
        500: {"model": ErrorResponse, "description": "Database not configured"},
    },
)
async def approve_prescription_endpoint(
    prescription_id: int,
    payload: PrescriptionApproveRequest,
    db: Session | None = Depends(get_db),
) -> PrescriptionResponse:
    """
    Validates physician changes, transitions status to APPROVED, and records approval timestamp.
    """
    try:
        updated_record = approve_prescription_record(db, prescription_id, payload)
        return format_prescription_response(updated_record)
    except PrescriptionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PrescriptionValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PrescriptionAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.post(
    "/{prescription_id}/reject",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Reject prescription draft",
    description="Marks a prescription draft as 'REJECTED' upon doctor review.",
    responses={
        200: {"model": PrescriptionResponse, "description": "Prescription marked as rejected"},
        400: {"model": ErrorResponse, "description": "Already approved or cannot be rejected"},
        404: {"model": ErrorResponse, "description": "Prescription ID not found"},
    },
)
async def reject_prescription_endpoint(
    prescription_id: int,
    payload: Optional[PrescriptionRejectRequest] = None,
    db: Session | None = Depends(get_db),
) -> PrescriptionResponse:
    """
    Physician rejects an unapproved prescription draft.
    """
    try:
        record = reject_prescription_record(db, prescription_id, payload)
        return format_prescription_response(record)
    except PrescriptionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PrescriptionValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PrescriptionAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get(
    "/{prescription_id}",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve prescription by ID",
    description="Retrieves a saved prescription and its approval status by primary key ID.",
    responses={
        200: {"model": PrescriptionResponse, "description": "Prescription details"},
        404: {"model": ErrorResponse, "description": "Prescription not found"},
    },
)
async def get_prescription_endpoint(
    prescription_id: int,
    db: Session | None = Depends(get_db),
) -> PrescriptionResponse:
    """
    Retrieves a single prescription record.
    """
    try:
        record = get_prescription_by_id(db, prescription_id)
        return format_prescription_response(record)
    except PrescriptionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PrescriptionAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get(
    "/session/{session_id}",
    response_model=PrescriptionListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve prescriptions by consultation session",
    description=(
        "Retrieves prescriptions associated with a specific consultation session. "
        "By default, only approved prescriptions are returned. "
        "Set include_pending=true to view unapproved drafts."
    ),
    responses={
        200: {"model": PrescriptionListResponse, "description": "List of session prescriptions"},
        404: {"model": ErrorResponse, "description": "Consultation session not found"},
    },
)
async def get_prescriptions_by_session_endpoint(
    session_id: int,
    include_pending: bool = Query(
        False,
        description="Whether to include unapproved PENDING_REVIEW drafts in the response",
    ),
    db: Session | None = Depends(get_db),
) -> PrescriptionListResponse:
    """
    Retrieves prescriptions for a given consultation session ID.
    Enforces that unapproved drafts are not exposed as approved prescriptions.
    """
    validate_session_exists(db, session_id)

    try:
        records = get_prescriptions_by_session(db, session_id, include_pending=include_pending)
        formatted_prescriptions = [format_prescription_response(r) for r in records]
        return PrescriptionListResponse(
            session_id=session_id,
            count=len(formatted_prescriptions),
            prescriptions=formatted_prescriptions,
        )
    except PrescriptionAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
