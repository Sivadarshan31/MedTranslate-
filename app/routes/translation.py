from fastapi import APIRouter
from app.schemas import LanguageItem, LanguageListResponse

router = APIRouter(prefix="/api", tags=["Translation"])


@router.get(
    "/languages",
    response_model=LanguageListResponse,
    summary="Get supported languages",
    description="Returns the list of languages currently supported by MediTranslate."
)
async def get_supported_languages() -> LanguageListResponse:
    """
    Retrieve supported languages for medical translation.
    Currently supports English ('en') and Hindi ('hi').
    """
    return LanguageListResponse(
        supported_languages=[
            LanguageItem(code="en", name="English"),
            LanguageItem(code="hi", name="Hindi"),
        ]
    )
