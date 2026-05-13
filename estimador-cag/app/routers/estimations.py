from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.services.llm_service import generate_estimation

router = APIRouter()


class EstimateRequest(BaseModel):
    transcription: str = Field(
        ...,
        min_length=10,
        description="Texto de la transcripción de la reunión a estimar.",
    )


class EstimateResponse(BaseModel):
    estimation: str
    model: str
    provider: str


def settings_dependency() -> Settings:
    return get_settings()


@router.post("/estimate", response_model=EstimateResponse)
def estimate(
    body: EstimateRequest,
    settings: Annotated[Settings, Depends(settings_dependency)],
) -> EstimateResponse:
    try:
        text, model_id, provider = generate_estimation(body.transcription, settings)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al llamar al proveedor LLM: {e!s}",
        ) from e
    return EstimateResponse(estimation=text, model=model_id, provider=provider)
