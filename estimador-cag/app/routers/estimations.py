from typing import Annotated, Literal
import json
import os
from pathlib import Path
import time

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import Settings, get_settings
from app.prompts.loader import render_estimation_prompt
from app.schemas import EstimationRequest, EstimationResponse
from app.services.llm_service import generate_estimation

router = APIRouter()

def settings_dependency() -> Settings:
    return get_settings()


@router.post("/estimate", response_model=EstimationResponse)
def estimate(
    body: EstimationRequest,
    settings: Annotated[Settings, Depends(settings_dependency)],
    prompt_version: Annotated[Literal["v1", "v2"], Query()] = "v1",
) -> EstimationResponse:
    try:
        system_prompt, user_prompt = render_estimation_prompt(body, version=prompt_version)
        text = generate_estimation(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            settings=settings,
        )
    except ValueError as e:
        # region agent log
        try:
            _payload = {
                "sessionId": "8c697b",
                "runId": "pre-fix",
                "hypothesisId": "H12_H13",
                "location": "estimador-cag/app/routers/estimations.py:32",
                "message": "estimate_value_error",
                "data": {"detail": str(e), "prompt_version": prompt_version},
                "timestamp": int(time.time() * 1000),
            }
            _log_path = Path(__file__).resolve().parents[3] / "debug-8c697b.log"
            with _log_path.open("a", encoding="utf-8") as _f:
                _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
        except Exception:
            pass
        # endregion
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        # region agent log
        try:
            _payload = {
                "sessionId": "8c697b",
                "runId": "pre-fix",
                "hypothesisId": "H15",
                "location": "estimador-cag/app/routers/estimations.py:43",
                "message": "estimate_unhandled_exception",
                "data": {
                    "error_type": type(e).__name__,
                    "error_detail": str(e),
                    "cwd": os.getcwd(),
                    "prompt_version": prompt_version,
                },
                "timestamp": int(time.time() * 1000),
            }
            _log_path = Path(__file__).resolve().parents[3] / "debug-8c697b.log"
            with _log_path.open("a", encoding="utf-8") as _f:
                _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
        except Exception:
            pass
        # endregion
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al llamar al proveedor LLM: {e!s}",
        ) from e
    return EstimationResponse(text=text, prompt_version=prompt_version)
